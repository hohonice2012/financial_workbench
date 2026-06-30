from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import httpx

from app.core.config import settings


@dataclass
class RemoteFile:
    source_file_id: str
    name: str
    path: str
    type: str = "file"
    size: int | None = None
    modified_at: str | None = None


class FeishuDriveConnector:
    def __init__(self, folder_token: str | None = None, access_token: str | None = None):
        self.folder_token = folder_token or settings.FEISHU_ROOT_FOLDER_TOKEN
        self.access_token = access_token
        self.base_url = "https://open.feishu.cn/open-apis"

    def _tenant_token(self) -> str:
        response = httpx.post(
            f"{self.base_url}/auth/v3/tenant_access_token/internal",
            json={"app_id": settings.FEISHU_APP_ID, "app_secret": settings.FEISHU_APP_SECRET},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        token = data.get("tenant_access_token")
        if not token:
            raise RuntimeError(f"Failed to get Feishu tenant token: {data}")
        return token

    def list_files(self) -> Iterable[RemoteFile]:
        if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET or not self.folder_token:
            raise RuntimeError("Feishu credentials or root folder token are not configured")
        token = self.access_token or self._tenant_token()
        yield from self._list_folder(token, self.folder_token, "")

    def list_children(self, folder_token: str | None = None) -> list[RemoteFile]:
        """List one folder level without downloading anything."""
        if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
            raise RuntimeError("Feishu credentials are not configured")
        token = self.access_token or self._tenant_token()
        return list(self._list_folder_page(token, folder_token or self.folder_token, ""))

    def list_tree(self, folder_token: str | None = None, max_depth: int = 2) -> list[RemoteFile]:
        if not settings.FEISHU_APP_ID or not settings.FEISHU_APP_SECRET:
            raise RuntimeError("Feishu credentials are not configured")
        token = self.access_token or self._tenant_token()
        root = folder_token or self.folder_token
        files: list[RemoteFile] = []

        def walk(current_token: str, prefix: str, depth: int) -> None:
            for item in self._list_folder_page(token, current_token, prefix):
                files.append(item)
                if item.type == "folder" and depth < max_depth:
                    walk(item.source_file_id, item.path, depth + 1)

        walk(root, "", 0)
        return files

    def _list_folder_page(self, token: str, folder_token: str, prefix: str) -> Iterable[RemoteFile]:
        page_token = None
        headers = {"Authorization": f"Bearer {token}"}
        while True:
            params = {"page_size": 200}
            if page_token:
                params["page_token"] = page_token
            params["folder_token"] = folder_token
            response = httpx.get(
                f"{self.base_url}/drive/v1/files",
                headers=headers,
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json().get("data", {})
            for item in data.get("files", []):
                name = item.get("name", "")
                file_type = item.get("type")
                token_value = item.get("file_token") or item.get("token")
                path = f"{prefix}/{name}".strip("/")
                if file_type == "folder":
                    yield RemoteFile(
                        source_file_id=token_value,
                        name=name,
                        path=path,
                        type="folder",
                        size=item.get("size"),
                        modified_at=str(item.get("modified_time") or ""),
                    )
                else:
                    yield RemoteFile(
                        source_file_id=token_value,
                        name=name,
                        path=path,
                        type=file_type or "file",
                        size=item.get("size"),
                        modified_at=str(item.get("modified_time") or ""),
                    )
            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

    def _list_folder(self, token: str, folder_token: str, prefix: str) -> Iterable[RemoteFile]:
        for item in self._list_folder_page(token, folder_token, prefix):
            if item.type == "folder":
                yield from self._list_folder(token, item.source_file_id, item.path)
            elif item.name.lower().endswith(".pdf"):
                yield item

    def download_file(self, source_file_id: str, target_path: str) -> None:
        token = self.access_token or self._tenant_token()
        response = httpx.get(
            f"{self.base_url}/drive/v1/files/{source_file_id}/download",
            headers={"Authorization": f"Bearer {token}"},
            timeout=120,
        )
        response.raise_for_status()
        target = Path(target_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
