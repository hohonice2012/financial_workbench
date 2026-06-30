from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.storage import sha256_file, store_pdf
from app.models import Job, Report, ReportChunk, ReportContent
from app.services.pdf_processor import pdf_processor
from app.services.report_ai_service import report_ai_service
from app.services.structured_pdf_service import structured_pdf_service
from financial_llm_kit.text import chunk_text, estimate_tokens


class IngestionService:
    def ingest_pdf(
        self,
        db: Session,
        file_path: str,
        source_id=None,
        source_file_id: str | None = None,
        job: Job | None = None,
    ) -> Report:
        source = Path(file_path)
        if not source.exists() or source.suffix.lower() != ".pdf":
            raise ValueError("PDF file not found")

        file_hash = sha256_file(source)
        existing = db.query(Report).filter(Report.file_hash == file_hash).first()
        if existing:
            return existing

        pdf_data = pdf_processor.process_pdf(str(source))
        report_date = pdf_data.get("report_date")
        if isinstance(report_date, datetime):
            report_date_value = report_date.date()
            year = str(report_date.year)
        else:
            report_date_value = None
            year = "unknown"

        stored_path = store_pdf(source, file_hash, broker=pdf_data.get("broker"), year=year)
        title_original = pdf_data.get("title") or source.stem

        title_zh = None
        summary = None
        key_points = None
        try:
            title_zh = report_ai_service.translate_title(title_original)
            summary, key_points = report_ai_service.summarize(title_original, pdf_data.get("full_text", ""))
        except Exception as exc:
            if job:
                job.error = f"AI processing failed for {source.name}: {exc}"

        report = Report(
            source_id=source_id,
            source_file_id=source_file_id,
            filename=source.name,
            title_original=title_original,
            title_zh=title_zh,
            broker=pdf_data.get("broker"),
            stock_codes=pdf_data.get("stock_codes") or [],
            company_name=pdf_data.get("company_name"),
            report_date=report_date_value,
            page_count=pdf_data.get("page_count"),
            file_hash=file_hash,
            file_path=str(stored_path),
            file_size=stored_path.stat().st_size,
            status="indexed",
        )
        db.add(report)
        db.flush()

        content = ReportContent(
            report_id=report.id,
            full_text=pdf_data.get("full_text", ""),
            summary=summary,
            key_points=key_points,
            extraction_meta=pdf_data.get("pdf_metadata"),
        )
        db.add(content)
        db.flush()

        structured_pdf_service.build_structure(db, report, force=True)

        chunks = chunk_text(pdf_data.get("full_text", ""), max_chars=3500)
        for index, chunk in enumerate(chunks):
            embedding = report_ai_service.embed(f"{title_original}\n{chunk[:3500]}")
            db.add(
                ReportChunk(
                    report_id=report.id,
                    chunk_index=index,
                    content=chunk,
                    embedding=report_ai_service.embedding_to_text(embedding),
                    token_count=estimate_tokens(chunk),
                )
            )

        db.commit()
        db.refresh(report)
        return report

    def ingest_folder(self, db: Session, folder_path: str, job: Job) -> None:
        folder = Path(folder_path)
        pdfs = list(folder.rglob("*.pdf")) if folder.exists() else []
        job.total = len(pdfs)
        job.status = "running"
        job.started_at = datetime.utcnow()
        db.commit()

        for pdf in pdfs:
            job.current_item = str(pdf)
            try:
                before = db.query(Report).count()
                self.ingest_pdf(db, str(pdf), job=job)
                after = db.query(Report).count()
                if after == before:
                    job.skipped += 1
                else:
                    job.processed += 1
            except Exception as exc:
                db.rollback()
                job.failed += 1
                job.error = str(exc)
            finally:
                db.add(job)
                db.commit()

        job.status = "succeeded" if job.failed == 0 else "failed"
        job.completed_at = datetime.utcnow()
        db.commit()


ingestion_service = IngestionService()
