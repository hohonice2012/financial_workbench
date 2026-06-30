"""
Celery worker startup script.

Run with:
    celery -A celery_worker.celery_app worker --loglevel=info

For Celery Beat (scheduler):
    celery -A celery_worker.celery_app beat --loglevel=info

Or combined:
    celery -A celery_worker.celery_app worker --beat --loglevel=info
"""

from app.tasks.batch_processing import celery_app

if __name__ == '__main__':
    celery_app.start()
