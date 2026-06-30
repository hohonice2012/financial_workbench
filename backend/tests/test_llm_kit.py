from pathlib import Path

from financial_llm_kit.text import chunk_text, estimate_tokens
from financial_llm_kit.vision import image_file_to_data_url


def test_chunk_text_splits_long_text():
    chunks = chunk_text("a" * 20 + "\n" + "b" * 20, max_chars=25)

    assert len(chunks) == 2
    assert chunks[0] == "a" * 20
    assert estimate_tokens(chunks[0]) > 0


def test_image_file_to_data_url_uses_actual_base64(tmp_path: Path):
    image = tmp_path / "small.png"
    image.write_bytes(b"abc")

    assert image_file_to_data_url(str(image)) == "data:image/png;base64,YWJj"
