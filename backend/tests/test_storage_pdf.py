from pathlib import Path

import fitz

from app.core.storage import sha256_file
from app.services.pdf_processor import PDFProcessor


def test_sha256_file_is_stable(tmp_path: Path):
    sample = tmp_path / "sample.pdf"
    sample.write_bytes(b"same-content")

    assert sha256_file(sample) == sha256_file(sample)


def test_pdf_processor_extracts_text_and_metadata(tmp_path: Path):
    pdf = tmp_path / "20260101-Goldman Sachs-Test.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "AAPL demand remains resilient")
    doc.save(pdf)
    doc.close()

    processor = PDFProcessor()
    data = processor.process_pdf(str(pdf))

    assert data["page_count"] == 1
    assert "AAPL demand" in data["full_text"]
    assert data["broker"] == "Goldman Sachs"
    assert data["report_date"].year == 2026
