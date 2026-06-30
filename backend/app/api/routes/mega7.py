from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, List
from pathlib import Path
import tempfile
import json
from datetime import datetime

from app.api.deps import get_database
from app.models import Mega7Report, Mega7Config
from app.services.mega7_processor import mega7_processor

router = APIRouter()


# In-memory task status tracking (in production, use Redis)
processing_tasks = {}

def _ensure_mega7_config(db: Session) -> Mega7Config:
    """Ensure config row exists with default keywords."""
    config = db.query(Mega7Config).first()
    if not config:
        config = Mega7Config(keywords=mega7_processor.DEFAULT_KEYWORDS)
        db.add(config)
        db.commit()
        db.refresh(config)
        return config
    if not config.keywords:
        config.keywords = mega7_processor.DEFAULT_KEYWORDS
        config.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(config)
    return config


@router.get("/config")
def get_mega7_config(db: Session = Depends(get_database)):
    """Get Mega7 keyword configuration."""
    config = _ensure_mega7_config(db)
    return {
        "keywords": config.keywords
    }


@router.post("/config")
def update_mega7_config(
    keywords: Dict[str, List[str]],
    db: Session = Depends(get_database)
):
    """Update Mega7 keyword configuration."""
    config = _ensure_mega7_config(db)
    # Merge updates on top of existing keywords
    merged_keywords = {**config.keywords, **keywords}
    config.keywords = merged_keywords
    config.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(config)
    
    return {
        "message": "Configuration updated successfully",
        "keywords": config.keywords
    }


@router.post("/process")
async def process_folder(
    background_tasks: BackgroundTasks,
    folder_path: str,
    db: Session = Depends(get_database)
):
    """
    Process PDFs from a folder for Mega7 analysis.
    
    Args:
        folder_path: Path to folder containing PDF reports
        
    Returns:
        Task ID for tracking progress
    """
    # Validate folder path
    folder = Path(folder_path)
    if not folder.exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Folder does not exist: {folder_path}"
        )
    
    if not folder.is_dir():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Path is not a directory: {folder_path}"
        )
    
    # Generate task ID
    task_id = f"mega7_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Initialize task status
    processing_tasks[task_id] = {
        "status": "pending",
        "total": 0,
        "processed": 0,
        "matched": 0,
        "failed": 0,
        "started_at": datetime.utcnow().isoformat(),
        "folder_path": folder_path
    }
    
    # Start background processing
    background_tasks.add_task(
        process_mega7_folder_direct,
        task_id,
        folder_path,
        db
    )
    
    return {
        "task_id": task_id,
        "message": "Processing started",
        "folder_path": folder_path
    }


@router.get("/status/{task_id}")
def get_task_status(task_id: str):
    """Get processing task status."""
    if task_id not in processing_tasks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    return processing_tasks[task_id]


@router.get("/reports")
def list_mega7_reports(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_database)
):
    """List all Mega7 reports."""
    reports = db.query(Mega7Report).order_by(
        Mega7Report.publish_date.desc()
    ).offset(skip).limit(limit).all()
    
    return {
        "total": db.query(Mega7Report).count(),
        "reports": [
            {
                "report_id": r.report_id,
                "original_filename": r.original_filename,
                "publish_date": r.publish_date.isoformat() if r.publish_date else None,
                "matched_keywords": r.matched_keywords,
                "structured_data": r.structured_data
            }
            for r in reports
        ]
    }


@router.get("/reports/{report_id}")
def get_mega7_report(report_id: str, db: Session = Depends(get_database)):
    """Get a specific Mega7 report."""
    report = db.query(Mega7Report).filter(
        Mega7Report.report_id == report_id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    return {
        "report_id": report.report_id,
        "original_filename": report.original_filename,
        "publish_date": report.publish_date.isoformat() if report.publish_date else None,
        "matched_keywords": report.matched_keywords,
        "structured_data": report.structured_data,
        "full_text": report.full_text
    }


@router.get("/export")
def export_mega7_reports(db: Session = Depends(get_database)):
    """Export all Mega7 reports as JSON file."""
    reports = db.query(Mega7Report).order_by(
        Mega7Report.publish_date.desc()
    ).all()
    
    export_data = []
    for report in reports:
        export_item = {
            "report_id": report.report_id,
            "publish_date": report.publish_date.isoformat() if report.publish_date else None,
            "original_filename": report.original_filename,
            **report.structured_data,  # Merge structured data
            "matched_keywords": report.matched_keywords,
            "full_text": report.full_text
        }
        export_data.append(export_item)
    
    # Create temporary file
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
    json.dump(export_data, temp_file, ensure_ascii=False, indent=2)
    temp_file.close()
    
    return FileResponse(
        path=temp_file.name,
        media_type="application/json",
        filename=f"mega7_reports_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        background=lambda: Path(temp_file.name).unlink()
    )


@router.delete("/reports/{report_id}")
def delete_mega7_report(report_id: str, db: Session = Depends(get_database)):
    """Delete a Mega7 report."""
    report = db.query(Mega7Report).filter(
        Mega7Report.report_id == report_id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    db.delete(report)
    db.commit()
    
    return {"message": "Report deleted successfully"}


def process_mega7_folder_direct(task_id: str, folder_path: str, db: Session):
    """Background task to process Mega7 folder directly."""
    try:
        # If task was cancelled before starting, exit early
        if processing_tasks.get(task_id, {}).get("status") == "cancelled":
            processing_tasks[task_id]["completed_at"] = datetime.utcnow().isoformat()
            print(f"[Mega7 Task {task_id}] Task cancelled before start")
            return

        processing_tasks[task_id]["status"] = "processing"
        
        # Find all PDF files
        folder = Path(folder_path)
        pdf_files = list(folder.rglob("*.pdf"))
        processing_tasks[task_id]["total"] = len(pdf_files)
        
        print(f"[Mega7 Task {task_id}] Found {len(pdf_files)} PDF files in {folder_path}")
        
        # Get keyword configuration
        config = db.query(Mega7Config).first()
        keywords_config = config.keywords if config else None
        
        # Process each PDF
        matched_count = 0
        failed_count = 0
        
        for pdf_file in pdf_files:
            # Check if task was cancelled
            if processing_tasks.get(task_id, {}).get("status") == "cancelled":
                print(f"[Mega7 Task {task_id}] Task cancelled by user")
                break
            
            try:
                # Process PDF
                result = mega7_processor.process_pdf(str(pdf_file), keywords_config)
                
                if result:
                    # Save to database
                    report = Mega7Report(
                        report_id=result["report_id"],
                        original_filename=result["original_filename"],
                        publish_date=result["publish_date"],
                        structured_data=result["structured_data"],
                        full_text=result["full_text"],
                        matched_keywords=result["matched_keywords"]
                    )
                    db.add(report)
                    db.commit()
                    
                    matched_count += 1
                    processing_tasks[task_id]["matched"] = matched_count
                    
                    print(f"[Mega7 Task {task_id}] Saved: {result['original_filename']}")
                
            except Exception as e:
                failed_count += 1
                processing_tasks[task_id]["failed"] = failed_count
                print(f"[Mega7 Task {task_id}] Failed to process {pdf_file.name}: {e}")
            
            finally:
                processing_tasks[task_id]["processed"] += 1
        
        # Update final status
        if processing_tasks.get(task_id, {}).get("status") == "cancelled":
            processing_tasks[task_id]["status"] = "cancelled"
        else:
            processing_tasks[task_id]["status"] = "completed"
            processing_tasks[task_id]["completed_at"] = datetime.utcnow().isoformat()
        
        print(f"[Mega7 Task {task_id}] Completed: {matched_count} matched, {failed_count} failed")
        
    except Exception as e:
        processing_tasks[task_id]["status"] = "failed"
        processing_tasks[task_id]["error"] = str(e)
        print(f"[Mega7 Task {task_id}] Task failed: {e}")
        import traceback
        traceback.print_exc()


@router.post("/cancel/{task_id}")
def cancel_task(task_id: str):
    """Cancel a running task."""
    if task_id not in processing_tasks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    if processing_tasks[task_id]["status"] in ["pending", "processing"]:
        processing_tasks[task_id]["status"] = "cancelled"
        processing_tasks[task_id]["completed_at"] = datetime.utcnow().isoformat()
        return {"message": "Task cancellation requested"}
    
    return {"message": f"Task is already {processing_tasks[task_id]['status']}"}


@router.get("/health/openai")
def health_openai():
    """Simple OpenAI connectivity check."""
    try:
        response = mega7_processor.client.chat.completions.create(
            model=mega7_processor.model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=5,
            temperature=0
        )
        message = response.choices[0].message.content if response.choices else ""
        return {
            "ok": True,
            "model": mega7_processor.model,
            "message": message
        }
    except Exception as e:
        return {
            "ok": False,
            "model": mega7_processor.model,
            "error": str(e)
        }
