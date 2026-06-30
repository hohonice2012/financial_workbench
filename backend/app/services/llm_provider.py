from functools import lru_cache

from app.core.config import settings
from financial_llm_kit import LLMClient


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient | None:
    if not settings.llm_enabled:
        return None
    return LLMClient(
        api_key=settings.AIHUB_API_KEY,
        base_url=settings.AIHUB_BASE_URL,
        model=settings.AIHUB_MODEL,
        embedding_model=settings.AIHUB_EMBEDDING_MODEL,
        vision_model=settings.AIHUB_VISION_MODEL,
    )


@lru_cache(maxsize=1)
def get_translation_llm_client() -> LLMClient | None:
    if not settings.llm_enabled:
        return None
    return LLMClient(
        api_key=settings.AIHUB_API_KEY,
        base_url=settings.AIHUB_BASE_URL,
        model=settings.AIHUB_TRANSLATION_MODEL,
        embedding_model=settings.AIHUB_EMBEDDING_MODEL,
        vision_model=settings.AIHUB_VISION_MODEL,
    )
