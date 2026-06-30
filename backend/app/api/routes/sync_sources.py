import tempfile
from datetime import datetime
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.connectors.feishu_drive import FeishuDriveConnector
from app.core.database import SessionLocal
from app.models import Job, SyncFile, SyncSource
from app.services.ingestion_service import ingestion_service

router = APIRouter()


class SyncSourceRequest(BaseModel):
    type: str = "feishu"
    name: str
    config: dict = {}
    enabled: bool = True


def serialize_source(source: SyncSource) -> dict:
    return {
        "id": str(source.id),
        "type": source.type,
        "name": source.name,
        "config": source.config,
        "enabled": source.enabled,
        "last_synced_at": source.last_synced_at.isoformat() if source.last_synced_at else None,
    }


@router.get("/")
def list_sources(db: Session = Depends(get_database)):
    return [serialize_source(source) for source in db.query(SyncSource).order_by(SyncSource.created_at.desc()).all()]


@router.post("/")
def create_source(request: SyncSourceRequest, db: Session = Depends(get_database)):
    source = SyncSource(type=request.type, name=request.name, config=request.config, enabled=request.enabled)
    db.add(source)
    db.commit()
    db.refresh(source)
    return serialize_source(source)


def _run_source_sync(source_id: str, job_id: str) -> None:
    db = SessionLocal()
    try:
        source = db.query(SyncSource).filter(SyncSource.id == source_id).first()
        job = db.query(Job).filter(Job.id == job_id).first()
        if not source or not job:
            return
        job.status = "running"
        job.started_at = datetime.utcnow()
        db.commit()

        connector = FeishuDriveConnector(folder_token=(source.config or {}).get("folder_token"))
        files = list(connector.list_files())
        job.total = len(files)
        db.commit()

        for remote in files:
            job.current_item = remote.path
            sync_file = db.query(SyncFile).filter(SyncFile.source_id == source.id, SyncFile.source_file_id == remote.source_file_id).first()
            if sync_file and sync_file.status == "imported":
                job.skipped += 1
                db.commit()
                continue
            if not sync_file:
                sync_file = SyncFile(source_id=source.id, source_file_id=remote.source_file_id, name=remote.name, path=remote.path)
                db.add(sync_file)
                db.flush()
            try:
                target = Path(tempfile.gettempdir()) / "financial_workbench_feishu" / remote.name
                connector.download_file(remote.source_file_id, str(target))
                report = ingestion_service.ingest_pdf(db, str(target), source_id=source.id, source_file_id=remote.source_file_id, job=job)
                sync_file.report_id = report.id
                sync_file.file_hash = report.file_hash
                sync_file.status = "imported"
                job.processed += 1
            except Exception as exc:
                db.rollback()
                sync_file.status = "failed"
                sync_file.error = str(exc)
                job.failed += 1
                job.error = str(exc)
                db.add(sync_file)
            finally:
                db.add(job)
                db.commit()

        source.last_synced_at = datetime.utcnow()
        job.status = "succeeded" if job.failed == 0 else "failed"
        job.completed_at = datetime.utcnow()
        db.commit()
    finally:
        db.close()


@router.post("/{source_id}/run")
def run_source(source_id: UUID, background_tasks: BackgroundTasks, db: Session = Depends(get_database)):
    source = db.query(SyncSource).filter(SyncSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Sync source not found")
    job = Job(type="feishu_sync", status="queued", payload={"source_id": str(source_id)})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_source_sync, str(source_id), str(job.id))
    return {"job_id": str(job.id), "status": job.status}
