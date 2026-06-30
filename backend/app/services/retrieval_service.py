import json
import math
from dataclasses import dataclass

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models import Report, ReportChunk, ReportContent
from app.services.report_ai_service import report_ai_service


@dataclass
class RetrievalHit:
    report_id: str
    report_title: str
    page_start: int | None
    content: str
    score: float


class RetrievalService:
    def search(self, db: Session, query: str, filters: dict | None = None, limit: int = 20) -> list[RetrievalHit]:
        filters = filters or {}
        report_query = db.query(Report)
        if report_filter := filters.get("report_ids"):
            report_query = report_query.filter(Report.id.in_(report_filter))
        if brokers := filters.get("broker"):
            report_query = report_query.filter(Report.broker.in_(brokers if isinstance(brokers, list) else [brokers]))
        if date_from := filters.get("date_from"):
            report_query = report_query.filter(Report.report_date >= date_from)
        if date_to := filters.get("date_to"):
            report_query = report_query.filter(Report.report_date <= date_to)
        report_ids = [r.id for r in report_query.all()]
        if not report_ids:
            return []

        like = f"%{query}%"
        chunks = (
            db.query(ReportChunk, Report)
            .join(Report, Report.id == ReportChunk.report_id)
            .filter(ReportChunk.report_id.in_(report_ids))
            .filter(or_(ReportChunk.content.ilike(like), Report.title_original.ilike(like), Report.title_zh.ilike(like)))
            .limit(limit)
            .all()
        )
        hits = [
            RetrievalHit(
                report_id=str(report.id),
                report_title=report.title_zh or report.title_original or report.filename,
                page_start=chunk.page_start,
                content=chunk.content[:1200],
                score=1.0,
            )
            for chunk, report in chunks
        ]

        query_embedding = report_ai_service.embed(query)
        if query_embedding:
            vector_hits = self._vector_search(db, query_embedding, report_ids, limit)
            hits.extend(vector_hits)

        seen: set[tuple[str, str]] = set()
        unique: list[RetrievalHit] = []
        for hit in sorted(hits, key=lambda item: item.score, reverse=True):
            key = (hit.report_id, hit.content[:80])
            if key not in seen:
                seen.add(key)
                unique.append(hit)
        return unique[:limit]

    def _vector_search(self, db: Session, query_embedding: list[float], report_ids, limit: int) -> list[RetrievalHit]:
        chunks = (
            db.query(ReportChunk, Report)
            .join(Report, Report.id == ReportChunk.report_id)
            .filter(ReportChunk.report_id.in_(report_ids), ReportChunk.embedding.isnot(None))
            .limit(200)
            .all()
        )
        hits: list[RetrievalHit] = []
        for chunk, report in chunks:
            try:
                embedding = json.loads(chunk.embedding)
                score = self._cosine(query_embedding, embedding)
            except Exception:
                continue
            hits.append(
                RetrievalHit(
                    report_id=str(report.id),
                    report_title=report.title_zh or report.title_original or report.filename,
                    page_start=chunk.page_start,
                    content=chunk.content[:1200],
                    score=score,
                )
            )
        return sorted(hits, key=lambda item: item.score, reverse=True)[:limit]

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        numerator = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        return numerator / (norm_a * norm_b) if norm_a and norm_b else 0.0

    @staticmethod
    def build_context(hits: list[RetrievalHit]) -> str:
        return "\n\n".join(f"[{i + 1}] {hit.report_title}\n{hit.content}" for i, hit in enumerate(hits))


retrieval_service = RetrievalService()
