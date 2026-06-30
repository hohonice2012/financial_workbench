from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.models import Job

router = APIRouter()


def serialize_job(job: Job) -> dict:
    return {
        "id": str(job.id),
        "type": job.type,
        "status": job.status,
        "current_item": job.current_item,
        "total": job.total,
        "processed": job.processed,
        "failed": job.failed,
        "skipped": job.skipped,
        "error": job.error,
        "payload": job.payload,
        "created_at": job.created_at.isoformat(),
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }


@router.get("/")
def list_jobs(db: Session = Depends(get_database)):
    try:
        return [serialize_job(job) for job in db.query(Job).order_by(Job.created_at.desc()).limit(100).all()]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail=f"任务数据库连接失败：{exc}") from exc


@router.get("/{job_id}")
def get_job(job_id: UUID, db: Session = Depends(get_database)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return serialize_job(job)
