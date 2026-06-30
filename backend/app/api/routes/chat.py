from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.models import ChatMessage, ChatSession, MessageRole
from app.services.llm_provider import get_llm_client
from app.services.retrieval_service import retrieval_service
from financial_llm_kit import ReportPrompts

router = APIRouter()


class CreateSessionRequest(BaseModel):
    scope: str = "current_report"
    report_id: UUID | None = None
    report_ids: list[UUID] = []


class SendMessageRequest(BaseModel):
    content: str


@router.post("/sessions")
def create_session(request: CreateSessionRequest, db: Session = Depends(get_database)):
    report_ids = [str(item) for item in request.report_ids]
    if request.report_id and str(request.report_id) not in report_ids:
        report_ids.append(str(request.report_id))
    session = ChatSession(report_id=request.report_id, scope=request.scope, report_ids=report_ids)
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": str(session.id), "scope": session.scope, "report_id": str(session.report_id) if session.report_id else None, "report_ids": session.report_ids}


@router.get("/sessions/{session_id}/messages")
def list_messages(session_id: UUID, db: Session = Depends(get_database)):
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    return [
        {"id": str(message.id), "role": message.role.value, "content": message.content, "created_at": message.created_at.isoformat()}
        for message in messages
    ]


@router.post("/sessions/{session_id}/messages")
def send_message(session_id: UUID, request: SendMessageRequest, db: Session = Depends(get_database)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    user_message = ChatMessage(session_id=session.id, role=MessageRole.USER, content=request.content)
    db.add(user_message)
    db.flush()

    filters = {}
    if session.scope in {"current_report", "selected_reports"} and session.report_ids:
        filters["report_ids"] = session.report_ids
    hits = retrieval_service.search(db, request.content, filters=filters, limit=8)
    context = retrieval_service.build_context(hits)
    client = get_llm_client()
    if client:
        answer = client.text(
            input=f"问题：{request.content}\n\n资料：\n{context}",
            instructions=ReportPrompts.qa_with_citations(),
        )
    else:
        answer = "AIHUB API key 未配置。已保存你的问题；配置后可使用研报问答。"

    assistant_message = ChatMessage(session_id=session.id, role=MessageRole.ASSISTANT, content=answer)
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    return {"id": str(assistant_message.id), "role": "assistant", "content": answer}
