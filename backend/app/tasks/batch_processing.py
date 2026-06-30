from celery import Celery
from celery.schedules import crontab
from pathlib import Path
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import List

from app.core.config import settings
from app.models import Report, ReportContent, ReportClassification, ClassificationType
from app.services.pdf_processor import pdf_processor
from app.services.classifier import classifier
from app.services.embeddings import embedding_service

# Create Celery app
celery_app = Celery(
    'research_reports',
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)

# Celery Beat schedule
celery_app.conf.beat_schedule = {
    'daily-report-ingestion': {
        'task': 'app.tasks.batch_processing.process_watched_folders',
        'schedule': crontab(hour=2, minute=0),  # Run at 2:00 AM UTC daily
    },
}


def get_db_session():
    """Create database session."""
    engine = create_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def find_new_pdfs(folder_path: str, since_hours: int = 24) -> List[Path]:
    """
    Find new PDF files in folder modified in last N hours.
    
    Args:
        folder_path: Path to folder
        since_hours: Look for files modified in last N hours
        
    Returns:
        List of PDF file paths
    """
    folder = Path(folder_path)
    if not folder.exists():
        return []
    
    cutoff_time = datetime.now().timestamp() - (since_hours * 3600)
    new_pdfs = []
    
    for pdf_file in folder.rglob("*.pdf"):
        if pdf_file.stat().st_mtime > cutoff_time:
            new_pdfs.append(pdf_file)
    
    return new_pdfs


@celery_app.task(name='app.tasks.batch_processing.process_single_pdf')
def process_single_pdf(file_path: str) -> dict:
    """
    Process a single PDF file.
    
    Args:
        file_path: Path to PDF file
        
    Returns:
        Processing result
    """
    db = get_db_session()
    
    try:
        # Check if already processed
        existing = db.query(Report).filter(Report.file_path == file_path).first()
        if existing:
            return {
                "status": "skipped",
                "message": "Already processed",
                "file": file_path
            }
        
        # Process PDF
        pdf_data = pdf_processor.process_pdf(file_path)
        
        # Create report record
        report = Report(
            filename=pdf_data['filename'],
            file_path=pdf_data['file_path'],
            file_size=pdf_data['file_size'],
            broker=pdf_data['broker'],
            title=pdf_data['title'],
            stock_codes=pdf_data['stock_codes'],
            company_name=pdf_data['company_name'],
            report_date=pdf_data['report_date'],
            page_count=pdf_data['page_count']
        )
        db.add(report)
        db.flush()
        
        # Generate embedding
        try:
            embedding_text = embedding_service.prepare_report_text_for_embedding(
                pdf_data['full_text'],
                title=pdf_data['title']
            )
            embedding = embedding_service.generate_embedding(embedding_text)
            embedding_str = str(embedding)
        except Exception as e:
            print(f"Failed to generate embedding: {e}")
            embedding_str = None
        
        # Create content record
        content = ReportContent(
            report_id=report.id,
            full_text=pdf_data['full_text'],
            embedding=embedding_str
        )
        db.add(content)
        
        # Classify report
        classifications = classifier.classify_report(
            pdf_data['full_text'],
            title=pdf_data['title'],
            stock_codes=pdf_data['stock_codes'],
            filename=pdf_data['filename']
        )
        
        # Save classifications
        for class_type, class_list in classifications.items():
            for class_value, confidence in class_list:
                classification = ReportClassification(
                    report_id=report.id,
                    classification_type=class_type,
                    classification_value=class_value,
                    confidence=confidence
                )
                db.add(classification)
        
        db.commit()
        
        return {
            "status": "success",
            "message": "Processed successfully",
            "file": file_path,
            "report_id": str(report.id)
        }
        
    except Exception as e:
        db.rollback()
        return {
            "status": "failed",
            "message": str(e),
            "file": file_path
        }
    finally:
        db.close()


@celery_app.task(name='app.tasks.batch_processing.process_watched_folders')
def process_watched_folders() -> dict:
    """
    Process all watched folders for new reports.
    
    This task runs daily via Celery Beat.
    
    Returns:
        Processing summary
    """
    watch_folders = settings.watch_folders_list
    
    total_processed = 0
    total_failed = 0
    total_skipped = 0
    
    for folder_path in watch_folders:
        # Find new PDFs (modified in last 48 hours to catch any missed files)
        new_pdfs = find_new_pdfs(folder_path, since_hours=48)
        
        print(f"Found {len(new_pdfs)} new PDF(s) in {folder_path}")
        
        for pdf_file in new_pdfs:
            result = process_single_pdf(str(pdf_file))
            
            if result['status'] == 'success':
                total_processed += 1
            elif result['status'] == 'failed':
                total_failed += 1
            elif result['status'] == 'skipped':
                total_skipped += 1
    
    summary = {
        "timestamp": datetime.utcnow().isoformat(),
        "folders_processed": len(watch_folders),
        "reports_processed": total_processed,
        "reports_failed": total_failed,
        "reports_skipped": total_skipped,
        "total_new_files": total_processed + total_failed
    }
    
    print(f"Daily processing complete: {summary}")
    
    return summary


@celery_app.task(name='app.tasks.batch_processing.process_folder')
def process_folder(folder_path: str) -> dict:
    """
    Process all PDFs in a folder (manual trigger).
    
    Args:
        folder_path: Path to folder
        
    Returns:
        Processing summary
    """
    folder = Path(folder_path)
    
    if not folder.exists():
        return {
            "status": "failed",
            "message": "Folder not found"
        }
    
    pdf_files = list(folder.rglob("*.pdf"))
    
    total_processed = 0
    total_failed = 0
    total_skipped = 0
    
    for pdf_file in pdf_files:
        result = process_single_pdf(str(pdf_file))
        
        if result['status'] == 'success':
            total_processed += 1
        elif result['status'] == 'failed':
            total_failed += 1
        elif result['status'] == 'skipped':
            total_skipped += 1
    
    return {
        "status": "completed",
        "folder": folder_path,
        "total_files": len(pdf_files),
        "processed": total_processed,
        "failed": total_failed,
        "skipped": total_skipped
    }
