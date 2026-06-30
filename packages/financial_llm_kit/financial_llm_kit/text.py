def chunk_text(text: str, max_chars: int = 4000) -> list[str]:
    if not text:
        return []
    paragraphs = text.splitlines()
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for paragraph in paragraphs:
        part = paragraph.strip()
        if not part:
            continue
        if current and size + len(part) > max_chars:
            chunks.append("\n".join(current))
            current = [part]
            size = len(part)
        else:
            current.append(part)
            size += len(part)
    if current:
        chunks.append("\n".join(current))
    return chunks


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)
