import base64
from pathlib import Path


def image_file_to_data_url(path: str) -> str:
    file_path = Path(path)
    suffix = file_path.suffix.lower().lstrip(".") or "png"
    mime = "jpeg" if suffix in {"jpg", "jpeg"} else suffix
    image = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return f"data:image/{mime};base64,{image}"
