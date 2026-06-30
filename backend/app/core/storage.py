import hashlib
import shutil
from pathlib import Path

from app.core.config import settings


def storage_root() -> Path:
    root = Path(settings.REPORT_STORAGE_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_inside_storage(path: str | Path) -> Path:
    resolved = Path(path).resolve()
    root = storage_root()
    if resolved != root and root not in resolved.parents:
        raise ValueError("File path is outside configured report storage")
    return resolved


def store_pdf(source_path: str | Path, file_hash: str, broker: str | None = None, year: str | None = None) -> Path:
    source = Path(source_path)
    safe_broker = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in (broker or "unknown")).strip() or "unknown"
    target_dir = storage_root() / (year or "unknown") / safe_broker
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{file_hash}.pdf"
    if not target.exists():
        shutil.copy2(source, target)
    return target
