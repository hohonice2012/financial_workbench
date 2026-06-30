import tempfile
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.connectors.feishu_drive import FeishuDriveConnector, RemoteFile
from app.core.database import SessionLocal
from app.models import Job
from app.services.feishu_oauth_service import feishu_oauth_service
from app.services.ingestion_service import ingestion_service

router = APIRouter()


DEFAULT_FEISHU_FOLDERS = [
    {
        "name": "红宝书HBS-每日晚11点-早8点更新",
        "folder_token": "TfP9fON5jlKrxPdvNTHcCNyrnJf",
        "url": "https://knolineban.feishu.cn/drive/folder/TfP9fON5jlKrxPdvNTHcCNyrnJf",
    },
    {
        "name": "研报+音频电话会议-公司+行业+宏观策略",
        "folder_token": "To4NfhCRIlbwGRdBZoTcOoo6nlc",
        "url": "https://knolineban.feishu.cn/drive/folder/To4NfhCRIlbwGRdBZoTcOoo6nlc",
    },
    {
        "name": "外资研报",
        "folder_token": "HAs0fSK3ClnkqbdQPf1c9IlvnBf",
        "url": "https://knolineban.feishu.cn/drive/folder/HAs0fSK3ClnkqbdQPf1c9IlvnBf",
    },
]


class PreviewRequest(BaseModel):
    folder_token: str
    recursive: bool = False
    max_depth: int = 2


class SelectedFeishuFile(BaseModel):
    source_file_id: str
    name: str
    path: str


class DownloadSelectedRequest(BaseModel):
    files: list[SelectedFeishuFile]


def serialize_file(file: RemoteFile) -> dict:
    return {
        "source_file_id": file.source_file_id,
        "name": file.name,
        "path": file.path,
        "type": file.type,
        "size": file.size,
        "modified_at": file.modified_at,
        "downloadable": file.name.lower().endswith(".pdf"),
    }


def get_feishu_user_token() -> str:
    access_token = feishu_oauth_service.get_access_token()
    if not access_token:
        raise HTTPException(status_code=401, detail="飞书授权已过期，请重新点击“飞书账号授权”。")
    return access_token


def feishu_error_detail(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        if exc.response.status_code == 403:
            return "飞书返回 403：当前授权账号没有这个云盘目录/文件的读取或下载权限，请重新授权并确认账号已加入该文件夹协作者。"
        if exc.response.status_code == 401:
            return "飞书授权已失效，请重新点击“飞书账号授权”。"
        return f"飞书接口请求失败：HTTP {exc.response.status_code} {exc.response.text[:300]}"
    return str(exc)


@router.get("/folders")
def default_folders():
    return DEFAULT_FEISHU_FOLDERS


@router.get("/oauth/status")
def oauth_status():
    return feishu_oauth_service.status()


@router.get("/oauth/start")
def oauth_start():
    return RedirectResponse(feishu_oauth_service.authorize_url())


@router.get("/oauth/callback")
def oauth_callback(code: str, state: str | None = None):
    try:
        feishu_oauth_service.exchange_code(code)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return HTMLResponse(
        """
        <html><body style="font-family: sans-serif; padding: 32px;">
        <h2>飞书账号授权成功</h2>
        <p>可以回到金融研报工作台继续预览云盘文件。</p>
        <script>setTimeout(() => window.close(), 1200)</script>
        </body></html>
        """
    )


@router.post("/preview")
def preview_folder(request: PreviewRequest):
    try:
        connector = FeishuDriveConnector(folder_token=request.folder_token, access_token=get_feishu_user_token())
        files = connector.list_tree(max_depth=request.max_depth) if request.recursive else connector.list_children()
        return {"files": [serialize_file(file) for file in files]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=feishu_error_detail(exc)) from exc


def _download_selected(job_id: str, files: list[dict]) -> None:
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.total = len(files)
        db.commit()
        access_token = feishu_oauth_service.get_access_token()
        if not access_token:
            job.status = "failed"
            job.error = "飞书授权已过期，请重新点击“飞书账号授权”。"
            job.completed_at = datetime.utcnow()
            db.commit()
            return
        connector = FeishuDriveConnector(access_token=access_token)
        temp_root = Path(tempfile.gettempdir()) / "financial_workbench_feishu_selected"
        for item in files:
            job.current_item = item["path"]
            db.add(job)
            db.commit()
            try:
                target = temp_root / item["name"]
                connector.download_file(item["source_file_id"], str(target))
                ingestion_service.ingest_pdf(db, str(target), source_file_id=item["source_file_id"], job=job)
                job.processed += 1
            except Exception as exc:
                db.rollback()
                job = db.query(Job).filter(Job.id == job_id).first()
                if not job:
                    return
                job.failed += 1
                job.error = feishu_error_detail(exc)
            finally:
                db.add(job)
                db.commit()
        job.status = "succeeded" if job.failed == 0 else "failed"
        job.completed_at = datetime.utcnow()
        db.commit()
    finally:
        db.close()


@router.post("/download-selected")
def download_selected(request: DownloadSelectedRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_database)):
    selected = [file.model_dump() for file in request.files if file.name.lower().endswith(".pdf")]
    if not selected:
        raise HTTPException(status_code=400, detail="No PDF files selected")
    get_feishu_user_token()
    job = Job(type="feishu_selected_download", status="queued", payload={"files": selected})
    db.add(job)
    db.commit()
    db.refresh(job)
    background_tasks.add_task(_download_selected, str(job.id), selected)
    return {"job_id": str(job.id), "status": job.status, "total": len(selected)}
