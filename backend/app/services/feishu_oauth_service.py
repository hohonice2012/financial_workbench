import json
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx

from app.core.config import settings


class FeishuOAuthService:
    def __init__(self):
        self.token_file = Path(settings.REPORT_STORAGE_DIR).parent / "feishu_user_token.json"

    def callback_url(self) -> str:
        return settings.FEISHU_OAUTH_REDIRECT_URI

    def authorize_url(self) -> str:
        params = {
            "app_id": settings.FEISHU_APP_ID,
            "redirect_uri": self.callback_url(),
            "scope": "offline_access drive:drive drive:drive:readonly search:drive",
            "state": "financial_workbench",
        }
        return f"https://open.feishu.cn/open-apis/authen/v1/index?{urlencode(params)}"

    def exchange_code(self, code: str) -> dict:
        response = httpx.post(
            "https://open.feishu.cn/open-apis/authen/v2/oauth/token",
            json={
                "grant_type": "authorization_code",
                "client_id": settings.FEISHU_APP_ID,
                "client_secret": settings.FEISHU_APP_SECRET,
                "code": code,
                "redirect_uri": self.callback_url(),
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        if "access_token" not in data:
            raise RuntimeError(f"Failed to exchange Feishu OAuth code: {data}")
        token_data = {
            "access_token": data["access_token"],
            "refresh_token": data.get("refresh_token"),
            "expires_at": int(time.time()) + int(data.get("expires_in", 0)) - 120,
            "raw": data,
        }
        self.save(token_data)
        return token_data

    def refresh(self, refresh_token: str) -> dict:
        response = httpx.post(
            "https://open.feishu.cn/open-apis/authen/v2/oauth/token",
            json={
                "grant_type": "refresh_token",
                "client_id": settings.FEISHU_APP_ID,
                "client_secret": settings.FEISHU_APP_SECRET,
                "refresh_token": refresh_token,
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        if "access_token" not in data:
            raise RuntimeError(f"Failed to refresh Feishu OAuth token: {data}")
        token_data = {
            "access_token": data["access_token"],
            "refresh_token": data.get("refresh_token", refresh_token),
            "expires_at": int(time.time()) + int(data.get("expires_in", 0)) - 120,
            "raw": data,
        }
        self.save(token_data)
        return token_data

    def save(self, token_data: dict) -> None:
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        self.token_file.write_text(json.dumps(token_data, ensure_ascii=False, indent=2), encoding="utf-8")

    def load(self) -> dict | None:
        if not self.token_file.exists():
            return None
        try:
            return json.loads(self.token_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None

    def get_access_token(self) -> str | None:
        token_data = self.load()
        if not token_data:
            return None
        if token_data.get("expires_at", 0) > int(time.time()):
            return token_data.get("access_token")
        refresh_token = token_data.get("refresh_token")
        if not refresh_token:
            return None
        return self.refresh(refresh_token).get("access_token")

    def status(self) -> dict:
        token_data = self.load()
        if not token_data:
            return {"authorized": False}
        expires_at = token_data.get("expires_at", 0)
        has_refresh_token = bool(token_data.get("refresh_token"))
        if expires_at <= int(time.time()) and not has_refresh_token:
            return {
                "authorized": False,
                "expired": True,
                "expires_at": expires_at,
                "has_refresh_token": False,
            }
        return {
            "authorized": True,
            "expired": expires_at <= int(time.time()),
            "expires_at": expires_at,
            "has_refresh_token": has_refresh_token,
        }


feishu_oauth_service = FeishuOAuthService()
