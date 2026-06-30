from typing import List
import json

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded only from environment or .env."""

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8-sig",
        case_sensitive=True,
        extra="ignore",
    )

    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/financial_workbench"
    )
    REDIS_URL: str = "redis://localhost:6379/0"

    AIHUB_API_KEY: str = ""
    AIHUB_BASE_URL: str = "https://aihub.gz4399.com/v1"
    AIHUB_MODEL: str = "gpt-5.2"
    AIHUB_TRANSLATION_MODEL: str = "Doubao-pro-32k"
    AIHUB_VISION_MODEL: str = "Doubao-vision-pro-32k"
    AIHUB_EMBEDDING_MODEL: str = "text-embedding-3-small"
    ENABLE_EMBEDDINGS: bool = False

    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_ROOT_FOLDER_TOKEN: str = ""
    FEISHU_SYNC_INTERVAL_MINUTES: int = 30
    FEISHU_OAUTH_REDIRECT_URI: str = "http://localhost:8000/api/feishu/oauth/callback"

    REPORT_STORAGE_DIR: str = Field(
        default="E:/financial_workbench_data/reports"
    )
    WATCH_FOLDERS: str = "[]"

    API_V1_PREFIX: str = "/api"
    CORS_ORIGINS: str = Field(
        default='["http://localhost:5173","http://127.0.0.1:5173","http://localhost:3000"]'
    )
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    AUTO_INIT_DB: bool = False

    @property
    def watch_folders_list(self) -> List[str]:
        try:
            return json.loads(self.WATCH_FOLDERS)
        except json.JSONDecodeError:
            return []

    @property
    def cors_origins_list(self) -> List[str]:
        try:
            return json.loads(self.CORS_ORIGINS)
        except json.JSONDecodeError:
            return ["http://localhost:5173", "http://localhost:3000"]

    @property
    def llm_enabled(self) -> bool:
        return bool(self.AIHUB_API_KEY.strip())

settings = Settings()
