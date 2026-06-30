from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.core.database import SessionLocal
from app.models import Job
from app.services.ingestion_service import ingestion_service

router = APIRouter()


class IngestFolderRequest(BaseModel):
    folder_path: str


def _run_ingest_folder(job_id: str, folder_path: str) -> None:
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            ingestion_service.ingest_folder(db, folder_path, job)
    finally:
        db.close()


@router.post("/ingest-folder")
def ingest_folder(request: IngestFolderRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_database)):
    job = Job(type="local_ingest", status="queued", payload={"folder_path": request.folder_path})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_run_ingest_folder, str(job.id), request.folder_path)
    return {"job_id": str(job.id), "status": job.status}


@router.get("/jobs/{job_id}")
def get_job(job_id: UUID, db: Session = Depends(get_database)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
