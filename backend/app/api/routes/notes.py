from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.models import Note, NoteReportLink

router = APIRouter()


class NoteRequest(BaseModel):
    title: str
    content_md: str = ""


class LinkReportRequest(BaseModel):
    report_id: UUID
    quote_text: str | None = None
    page_number: int | None = None


def serialize_note(note: Note) -> dict:
    return {
        "id": str(note.id),
        "title": note.title,
        "content_md": note.content_md,
        "status": note.status,
        "reports": [
            {
                "report_id": str(link.report_id),
                "quote_text": link.quote_text,
                "page_number": link.page_number,
            }
            for link in note.report_links
        ],
        "updated_at": note.updated_at.isoformat(),
    }


@router.get("/")
def list_notes(db: Session = Depends(get_database)):
    return [serialize_note(note) for note in db.query(Note).order_by(Note.updated_at.desc()).all()]


@router.post("/")
def create_note(request: NoteRequest, db: Session = Depends(get_database)):
    note = Note(title=request.title, content_md=request.content_md)
    db.add(note)
    db.commit()
    db.refresh(note)
    return serialize_note(note)


@router.get("/{note_id}")
def get_note(note_id: UUID, db: Session = Depends(get_database)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return serialize_note(note)


@router.patch("/{note_id}")
def update_note(note_id: UUID, request: NoteRequest, db: Session = Depends(get_database)):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    note.title = request.title
    note.content_md = request.content_md
    db.commit()
    db.refresh(note)
    return serialize_note(note)


@router.delete("/{note_id}")
def delete_note(note_id: UUID, db: Session = Depends(get_database)):
    db.query(Note).filter(Note.id == note_id).delete()
    db.commit()
    return {"ok": True}


@router.post("/{note_id}/link-report")
def link_report(note_id: UUID, request: LinkReportRequest, db: Session = Depends(get_database)):
    link = NoteReportLink(note_id=note_id, report_id=request.report_id, quote_text=request.quote_text, page_number=request.page_number)
    db.add(link)
    db.commit()
    return {"ok": True}


@router.delete("/{note_id}/link-report/{report_id}")
def unlink_report(note_id: UUID, report_id: UUID, db: Session = Depends(get_database)):
    db.query(NoteReportLink).filter(NoteReportLink.note_id == note_id, NoteReportLink.report_id == report_id).delete()
    db.commit()
    return {"ok": True}
