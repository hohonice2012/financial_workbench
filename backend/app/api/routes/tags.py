from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.models import ReportTag, Tag

router = APIRouter()


class TagRequest(BaseModel):
    name: str
    color: str = "#0f766e"
    type: str = "user"


@router.get("/")
def list_tags(db: Session = Depends(get_database)):
    return [{"id": str(tag.id), "name": tag.name, "color": tag.color, "type": tag.type} for tag in db.query(Tag).order_by(Tag.name).all()]


@router.post("/")
def create_tag(request: TagRequest, db: Session = Depends(get_database)):
    tag = db.query(Tag).filter(Tag.name == request.name).first()
    if not tag:
        tag = Tag(name=request.name, color=request.color, type=request.type)
        db.add(tag)
        db.commit()
        db.refresh(tag)
    return {"id": str(tag.id), "name": tag.name, "color": tag.color, "type": tag.type}


@router.post("/{tag_id}/reports/{report_id}")
def attach_tag(tag_id: UUID, report_id: UUID, db: Session = Depends(get_database)):
    if not db.query(Tag).filter(Tag.id == tag_id).first():
        raise HTTPException(status_code=404, detail="Tag not found")
    link = db.query(ReportTag).filter(ReportTag.tag_id == tag_id, ReportTag.report_id == report_id).first()
    if not link:
        db.add(ReportTag(tag_id=tag_id, report_id=report_id))
        db.commit()
    return {"ok": True}


@router.delete("/{tag_id}/reports/{report_id}")
def detach_tag(tag_id: UUID, report_id: UUID, db: Session = Depends(get_database)):
    db.query(ReportTag).filter(ReportTag.tag_id == tag_id, ReportTag.report_id == report_id).delete()
    db.commit()
    return {"ok": True}
