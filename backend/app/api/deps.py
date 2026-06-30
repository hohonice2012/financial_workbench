from typing import Generator
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings


# 直接使用 get_db，不要再包装一层
get_database = get_db


def verify_openai_key() -> str:
    """
    Verify OpenAI API key is configured.
    
    Returns:
        OpenAI API key
        
    Raises:
        HTTPException if API key is not configured
    """
    if not settings.AIHUB_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AIHUB API key is not configured"
        )
    return settings.AIHUB_API_KEY
