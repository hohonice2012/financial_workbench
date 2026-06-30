from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.services.llm_provider import get_llm_client
from app.services.retrieval_service import retrieval_service
from financial_llm_kit import ReportPrompts

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    mode: str = "hybrid"
    filters: dict = {}
    limit: int = 20


class AskRequest(SearchRequest):
    pass


@router.post("/")
def search_reports(request: SearchRequest, db: Session = Depends(get_database)):
    hits = retrieval_service.search(db, request.query, request.filters, request.limit)
    return {"hits": [hit.__dict__ for hit in hits]}


@router.post("/ask")
def ask_reports(request: AskRequest, db: Session = Depends(get_database)):
    hits = retrieval_service.search(db, request.query, request.filters, request.limit)
    context = retrieval_service.build_context(hits)
    client = get_llm_client()
    if not client:
        raise HTTPException(status_code=503, detail="AIHUB API key is not configured")
    answer = client.text(
        input=f"问题：{request.query}\n\n资料：\n{context}",
        instructions=ReportPrompts.qa_with_citations(),
    )
    return {"answer": answer, "sources": [hit.__dict__ for hit in hits]}
