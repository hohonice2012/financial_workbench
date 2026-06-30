from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.core.storage import ensure_inside_storage
from app.models import Bookmark, Report, ReportAsset, ReportBlock, ReportContent
from app.services.report_ai_service import report_ai_service
from app.services.structured_pdf_service import structured_pdf_service
from financial_llm_kit.text import chunk_text

router = APIRouter()


class BookmarkRequest(BaseModel):
    mark_type: str = "favorite"
    note: str | None = None


def serialize_report(report: Report) -> dict:
    return {
        "id": str(report.id),
        "filename": report.filename,
        "title_original": report.title_original,
        "title_zh": report.title_zh,
        "broker": report.broker,
        "stock_codes": report.stock_codes or [],
        "company_name": report.company_name,
        "report_date": report.report_date.isoformat() if report.report_date else None,
        "page_count": report.page_count,
        "file_size": report.file_size,
        "status": report.status,
        "summary": report.content.summary if report.content else None,
        "bookmarked": bool(report.bookmarks),
        "created_at": report.created_at.isoformat(),
        "updated_at": report.updated_at.isoformat(),
    }


@router.get("/")
def list_reports(
    q: str | None = None,
    broker: str | None = None,
    stock_code: str | None = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_database),
):
    query = db.query(Report)
    if q:
        like = f"%{q}%"
        query = query.filter((Report.title_original.ilike(like)) | (Report.title_zh.ilike(like)) | (Report.filename.ilike(like)))
    if broker:
        query = query.filter(Report.broker.ilike(f"%{broker}%"))
    if stock_code:
        query = query.filter(Report.stock_codes.contains([stock_code]))
    total = query.count()
    reports = query.order_by(Report.report_date.desc().nullslast(), Report.created_at.desc()).offset(skip).limit(limit).all()
    return {"total": total, "reports": [serialize_report(report) for report in reports]}


@router.post("/translate-missing-titles")
def translate_missing_titles(limit: int = 30, db: Session = Depends(get_database)):
    reports = (
        db.query(Report)
        .filter(or_(Report.title_zh.is_(None), Report.title_zh == ""))
        .order_by(Report.created_at.desc())
        .limit(limit)
        .all()
    )
    updated = []
    errors = []
    for report in reports:
        try:
            title = report_ai_service.translate_title(report.title_original or report.filename)
            if title:
                report.title_zh = title
                updated.append(report)
        except Exception as exc:
            errors.append({"report_id": str(report.id), "error": str(exc)})
    db.commit()
    return {
        "updated": len(updated),
        "errors": errors,
        "reports": [serialize_report(report) for report in updated],
    }


@router.post("/{report_id}/translate-title")
def translate_report_title(report_id: UUID, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    try:
        title = report_ai_service.translate_title(report.title_original or report.filename)
    except Exception as exc:
        detail = str(exc)
        if "AIHUB API key is not configured" in detail:
            detail = "AIHUB_API_KEY 未配置，无法生成标题翻译。请在 .env 配置 AIHUB_API_KEY 后重启后端。"
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from exc
    if title:
        report.title_zh = title
        db.commit()
        db.refresh(report)
    return serialize_report(report)


@router.get("/{report_id}")
def get_report(report_id: UUID, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return serialize_report(report)


@router.get("/{report_id}/content")
def get_content(report_id: UUID, db: Session = Depends(get_database)):
    content = db.query(ReportContent).filter(ReportContent.report_id == report_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Report content not found")
    return {
        "report_id": str(report_id),
        "full_text": content.full_text,
        "translated_text": content.translated_text,
        "summary": content.summary,
        "key_points": content.key_points,
    }


def serialize_block(block: ReportBlock) -> dict:
    return {
        "id": str(block.id),
        "page_number": block.page_number,
        "block_index": block.block_index,
        "block_type": block.block_type,
        "bbox": block.bbox,
        "content": block.content,
        "content_md": block.content_md,
        "content_zh_md": block.content_zh_md,
        "asset_id": str(block.asset_id) if block.asset_id else None,
        "asset_url": f"/api/reports/{block.report_id}/assets/{block.asset_id}" if block.asset_id else None,
        "meta": block.meta or {},
    }


@router.get("/{report_id}/structured")
def get_structured_content(report_id: UUID, rebuild: bool = False, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if rebuild or not report.blocks:
        diagnostics = structured_pdf_service.build_structure(db, report, force=rebuild)
        db.refresh(report)
    else:
        diagnostics = structured_pdf_service.diagnostics(report)
    blocks = (
        db.query(ReportBlock)
        .filter(ReportBlock.report_id == report_id)
        .order_by(ReportBlock.block_index.asc())
        .all()
    )
    return {
        "report_id": str(report_id),
        "diagnostics": diagnostics,
        "blocks": [serialize_block(block) for block in blocks],
    }


@router.post("/{report_id}/structured/rebuild")
def rebuild_structured_content(report_id: UUID, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    diagnostics = structured_pdf_service.build_structure(db, report, force=True)
    return {"diagnostics": diagnostics}


@router.get("/{report_id}/pdf")
def get_pdf(report_id: UUID, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    try:
        pdf_path = ensure_inside_storage(report.file_path)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not Path(pdf_path).exists():
        raise HTTPException(status_code=404, detail="PDF file not found")
    return FileResponse(str(pdf_path), media_type="application/pdf", headers={"Content-Disposition": "inline"})


@router.get("/{report_id}/assets/{asset_id}")
def get_report_asset(report_id: UUID, asset_id: UUID, db: Session = Depends(get_database)):
    asset = (
        db.query(ReportAsset)
        .filter(ReportAsset.id == asset_id, ReportAsset.report_id == report_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    try:
        asset_path = ensure_inside_storage(asset.file_path)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not Path(asset_path).exists():
        raise HTTPException(status_code=404, detail="Asset file not found")
    return FileResponse(str(asset_path), media_type=asset.mime_type or "application/octet-stream")


@router.post("/{report_id}/translate")
def translate_report(report_id: UUID, db: Session = Depends(get_database)):
    content = db.query(ReportContent).filter(ReportContent.report_id == report_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Report content not found")
    if not content.translated_text:
        try:
            content.translated_text = report_ai_service.translate_full_text(content.full_text or "")
            db.commit()
        except Exception as exc:
            detail = str(exc)
            if "AIHUB API key is not configured" in detail:
                detail = "AIHUB_API_KEY 未配置，无法生成翻译。请在 .env 配置 AIHUB_API_KEY 后重启后端。"
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from exc
    return {"translated_text": content.translated_text}


@router.post("/{report_id}/translate-step")
def translate_report_step(report_id: UUID, max_chunks: int = 1, db: Session = Depends(get_database)):
    content = db.query(ReportContent).filter(ReportContent.report_id == report_id).first()
    if not content:
        raise HTTPException(status_code=404, detail="Report content not found")
    if content.translated_text and (content.extraction_meta or {}).get("translation", {}).get("done"):
        meta = (content.extraction_meta or {}).get("translation", {})
        return {
            "translated_text": content.translated_text,
            "processed": meta.get("processed", meta.get("total", 0)),
            "total": meta.get("total", 0),
            "done": True,
        }

    chunks = chunk_text(content.full_text or "", max_chars=1800)
    if not chunks:
        content.translated_text = ""
        meta = dict(content.extraction_meta or {})
        meta["translation"] = {"processed": 0, "total": 0, "done": True}
        content.extraction_meta = meta
        db.commit()
        return {"translated_text": "", "processed": 0, "total": 0, "done": True}

    meta = dict(content.extraction_meta or {})
    progress = dict(meta.get("translation") or {})
    if progress.get("source_length") != len(content.full_text or "") or progress.get("total") != len(chunks):
        progress = {
            "processed": 0,
            "total": len(chunks),
            "source_length": len(content.full_text or ""),
            "done": False,
        }
        content.translated_text = ""

    processed = int(progress.get("processed") or 0)
    max_chunks = max(1, min(max_chunks, 5))
    try:
        for index in range(processed, min(processed + max_chunks, len(chunks))):
            translated = report_ai_service.translate_text_chunk(chunks[index])
            section = f"\n\n---\n\n<!-- chunk:{index + 1}/{len(chunks)} -->\n\n{translated.strip()}"
            content.translated_text = f"{content.translated_text or ''}{section}"
            progress["processed"] = index + 1
            progress["done"] = index + 1 >= len(chunks)
            meta["translation"] = progress
            content.extraction_meta = meta
            db.commit()
    except Exception as exc:
        detail = str(exc)
        if "AIHUB API key is not configured" in detail:
            detail = "AIHUB_API_KEY 未配置，无法生成翻译。请在 .env 配置 AIHUB_API_KEY 后重启后端。"
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from exc

    return {
        "translated_text": content.translated_text,
        "processed": progress.get("processed", 0),
        "total": len(chunks),
        "done": bool(progress.get("done")),
    }


@router.post("/{report_id}/vision-translate-step")
def vision_translate_step(report_id: UUID, max_blocks: int = 1, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if not report.blocks:
        structured_pdf_service.build_structure(db, report, force=False)
        db.refresh(report)

    image_blocks_query = (
        db.query(ReportBlock)
        .filter(
            ReportBlock.report_id == report_id,
            ReportBlock.block_type.in_(["page_image", "figure"]),
            ReportBlock.asset_id.isnot(None),
        )
        .order_by(ReportBlock.block_index.asc())
    )
    image_blocks = image_blocks_query.all()
    pending = [block for block in image_blocks if not (block.content_zh_md or "").strip()]
    max_blocks = max(1, min(max_blocks, 3))

    context = report.title_zh or report.title_original or report.filename
    processed_now = 0
    for block in pending[:max_blocks]:
        if not block.asset:
            continue
        try:
            asset_path = ensure_inside_storage(block.asset.file_path)
            markdown = report_ai_service.translate_image_page(str(asset_path), context=context)
        except Exception as exc:
            detail = str(exc)
            if "AIHUB API key is not configured" in detail:
                detail = "AIHUB_API_KEY 未配置，无法识别图片页。请在 .env 配置 AIHUB_API_KEY 后重启后端。"
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from exc
        block.content_zh_md = markdown
        block.meta = {**(block.meta or {}), "vision_translated": True}
        processed_now += 1
        db.commit()

    done_count = image_blocks_query.filter(ReportBlock.content_zh_md.isnot(None), ReportBlock.content_zh_md != "").count()
    blocks = (
        db.query(ReportBlock)
        .filter(ReportBlock.report_id == report_id)
        .order_by(ReportBlock.block_index.asc())
        .all()
    )
    return {
        "processed": done_count,
        "processed_now": processed_now,
        "total": len(image_blocks),
        "done": done_count >= len(image_blocks),
        "blocks": [serialize_block(block) for block in blocks],
    }


@router.post("/{report_id}/summarize")
def summarize_report(report_id: UUID, db: Session = Depends(get_database)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report or not report.content:
        raise HTTPException(status_code=404, detail="Report not found")
    try:
        summary, key_points = report_ai_service.summarize(report.title_original or report.filename, report.content.full_text or "")
    except Exception as exc:
        detail = str(exc)
        if "AIHUB API key is not configured" in detail:
            detail = "AIHUB_API_KEY 未配置，无法生成摘要。请在 .env 配置 AIHUB_API_KEY 后重启后端。"
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from exc
    report.content.summary = summary
    report.content.key_points = key_points
    db.commit()
    return {"summary": summary, "key_points": key_points}


@router.post("/{report_id}/bookmark")
def bookmark_report(report_id: UUID, request: BookmarkRequest, db: Session = Depends(get_database)):
    if not db.query(Report).filter(Report.id == report_id).first():
        raise HTTPException(status_code=404, detail="Report not found")
    bookmark = db.query(Bookmark).filter(Bookmark.report_id == report_id, Bookmark.mark_type == request.mark_type).first()
    if not bookmark:
        bookmark = Bookmark(report_id=report_id, mark_type=request.mark_type)
        db.add(bookmark)
    bookmark.note = request.note
    db.commit()
    return {"ok": True}


@router.delete("/{report_id}/bookmark")
def delete_bookmark(report_id: UUID, mark_type: str = "favorite", db: Session = Depends(get_database)):
    db.query(Bookmark).filter(Bookmark.report_id == report_id, Bookmark.mark_type == mark_type).delete()
    db.commit()
    return {"ok": True}
