from io import BytesIO

import pytest
from pypdf import PdfWriter

from app.cv import extract_pdf_text, parse_cv


def test_parse_cv_extracts_skills():
    profile = parse_cv(
        "Core skills: Python, FastAPI, NestJS, RAG. Built a web application."
    )
    assert "Python" in profile.skills
    assert "FastAPI" in profile.skills
    assert "NestJS" in profile.skills
    assert "RAG" in profile.skills


def test_parse_cv_extracts_years_without_inventing():
    profile = parse_cv("2024 - 2026\n2+ years of experience.")
    assert "2024 - 2026" in profile.years
    assert "2+ years" in profile.years


def test_parse_cv_does_not_invent_years():
    profile = parse_cv("Python and NestJS.")
    assert profile.years == []


def test_parse_cv_skips_unknown_skills():
    profile = parse_cv("Python and COBOL.")
    assert "Python" in profile.skills
    assert "COBOL" not in profile.skills


def test_extract_pdf_text_rejects_invalid_bytes():
    with pytest.raises(ValueError):
        extract_pdf_text(b"not a pdf")


def test_extract_pdf_text_rejects_blank_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = BytesIO()
    writer.write(buffer)
    with pytest.raises(ValueError):
        extract_pdf_text(buffer.getvalue())
