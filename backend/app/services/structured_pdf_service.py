from pathlib import Path
from uuid import UUID

import fitz
from sqlalchemy.orm import Session

from app.core.storage import ensure_inside_storage, storage_root
from app.models import Report, ReportAsset, ReportBlock, ReportPage


class StructuredPDFService:
    """Build page/block/asset records for a report PDF."""

    def build_structure(self, db: Session, report: Report, force: bool = False) -> dict:
        if report.pages and not force:
            return self.diagnostics(report)

        db.query(ReportBlock).filter(ReportBlock.report_id == report.id).delete()
        db.query(ReportAsset).filter(ReportAsset.report_id == report.id).delete()
        db.query(ReportPage).filter(ReportPage.report_id == report.id).delete()
        db.flush()

        pdf_path = ensure_inside_storage(report.file_path)
        asset_dir = storage_root() / "assets" / str(report.id)
        asset_dir.mkdir(parents=True, exist_ok=True)

        doc = fitz.open(pdf_path)
        block_index = 0
        scanned_pages = 0
        image_blocks = 0
        text_blocks = 0

        for page_number, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            images = page.get_images(full=True)
            page_image_path = None
            is_scanned = self._looks_scanned(page, text, images)
            if is_scanned:
                scanned_pages += 1
                page_image_path = self._save_page_image(page, asset_dir, page_number)

            page_record = ReportPage(
                report_id=report.id,
                page_number=page_number,
                width=float(page.rect.width),
                height=float(page.rect.height),
                text_length=len(text),
                image_count=len(images),
                is_scanned=is_scanned,
                page_image_path=str(page_image_path) if page_image_path else None,
            )
            db.add(page_record)
            db.flush()

            if is_scanned and page_image_path:
                asset = ReportAsset(
                    report_id=report.id,
                    page_id=page_record.id,
                    page_number=page_number,
                    asset_type="page_image",
                    file_path=str(page_image_path),
                    mime_type="image/png",
                    width=round(page.rect.width),
                    height=round(page.rect.height),
                    bbox=[0, 0, float(page.rect.width), float(page.rect.height)],
                    meta={"reason": "text layer unavailable or unusable"},
                )
                db.add(asset)
                db.flush()
                db.add(
                    ReportBlock(
                        report_id=report.id,
                        page_id=page_record.id,
                        page_number=page_number,
                        block_index=block_index,
                        block_type="page_image",
                        bbox=[0, 0, float(page.rect.width), float(page.rect.height)],
                        content_md=f"![Page {page_number}](/api/reports/{report.id}/assets/{asset.id})",
                        asset_id=asset.id,
                        meta={"needs_ocr": True},
                    )
                )
                block_index += 1
                image_blocks += 1
                continue

            page_dict = page.get_text("dict")
            for block in page_dict.get("blocks", []):
                bbox = [float(x) for x in block.get("bbox", [])]
                if block.get("type") == 0:
                    block_text = self._text_from_block(block)
                    if not block_text:
                        continue
                    db.add(
                        ReportBlock(
                            report_id=report.id,
                            page_id=page_record.id,
                            page_number=page_number,
                            block_index=block_index,
                            block_type=self._guess_text_type(block_text),
                            bbox=bbox,
                            content=block_text,
                            content_md=block_text,
                        )
                    )
                    block_index += 1
                    text_blocks += 1
                elif block.get("type") == 1 and block.get("image"):
                    asset_path = self._save_embedded_image(block, asset_dir, page_number, image_blocks)
                    asset = ReportAsset(
                        report_id=report.id,
                        page_id=page_record.id,
                        page_number=page_number,
                        asset_type="image",
                        file_path=str(asset_path),
                        mime_type=f"image/{block.get('ext', 'png')}",
                        width=block.get("width"),
                        height=block.get("height"),
                        bbox=bbox,
                        meta={"ext": block.get("ext")},
                    )
                    db.add(asset)
                    db.flush()
                    db.add(
                        ReportBlock(
                            report_id=report.id,
                            page_id=page_record.id,
                            page_number=page_number,
                            block_index=block_index,
                            block_type="figure",
                            bbox=bbox,
                            content_md=f"![Figure p{page_number}](/api/reports/{report.id}/assets/{asset.id})",
                            asset_id=asset.id,
                        )
                    )
                    block_index += 1
                    image_blocks += 1

        doc.close()
        db.commit()
        return {
            "pages": report.page_count or 0,
            "scanned_pages": scanned_pages,
            "text_blocks": text_blocks,
            "image_blocks": image_blocks,
            "is_image_pdf": scanned_pages > 0 and scanned_pages >= (report.page_count or 0) * 0.6,
        }

    def diagnostics(self, report: Report) -> dict:
        page_count = len(report.pages)
        scanned_pages = sum(1 for page in report.pages if page.is_scanned)
        return {
            "pages": page_count,
            "scanned_pages": scanned_pages,
            "text_blocks": sum(1 for block in report.blocks if block.block_type not in {"figure", "page_image"}),
            "image_blocks": sum(1 for block in report.blocks if block.block_type in {"figure", "page_image"}),
            "is_image_pdf": page_count > 0 and scanned_pages >= page_count * 0.6,
        }

    @staticmethod
    def _looks_scanned(page: fitz.Page, text: str, images: list) -> bool:
        if len(text) > 120:
            return False
        if not images:
            return False
        page_area = float(page.rect.width * page.rect.height)
        for image in images:
            width = image[2] or 0
            height = image[3] or 0
            if width * height > page_area * 3:
                return True
        return len(text) < 30 and bool(images)

    @staticmethod
    def _text_from_block(block: dict) -> str:
        lines: list[str] = []
        for line in block.get("lines", []):
            text = "".join(span.get("text", "") for span in line.get("spans", []))
            if text.strip():
                lines.append(text.strip())
        return "\n".join(lines).strip()

    @staticmethod
    def _guess_text_type(text: str) -> str:
        if len(text) < 160 and "\n" not in text:
            return "heading"
        return "text"

    @staticmethod
    def _save_page_image(page: fitz.Page, asset_dir: Path, page_number: int) -> Path:
        target = asset_dir / f"page_{page_number:03d}.png"
        if not target.exists():
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            pix.save(target)
        return target

    @staticmethod
    def _save_embedded_image(block: dict, asset_dir: Path, page_number: int, index: int) -> Path:
        ext = block.get("ext") or "png"
        target = asset_dir / f"page_{page_number:03d}_image_{index:03d}.{ext}"
        if not target.exists():
            target.write_bytes(block["image"])
        return target


structured_pdf_service = StructuredPDFService()
