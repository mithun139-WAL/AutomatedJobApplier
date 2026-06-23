"""
Tests for ResumeExtractionService — PDF and DOCX text extraction.
"""
from __future__ import annotations

import io

import pytest

from app.services.resume.extraction import ResumeExtractionService


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

class TestFileValidation:

    def test_rejects_invalid_extension(self):
        f = io.BytesIO(b"fake content")
        ok, error = ResumeExtractionService.validate_file(f, "resume.exe", "application/pdf")
        assert not ok
        assert "Unsupported file extension" in error

    def test_rejects_invalid_mime_type(self):
        f = io.BytesIO(b"fake content")
        ok, error = ResumeExtractionService.validate_file(f, "resume.pdf", "image/jpeg")
        assert not ok
        assert "Unsupported MIME type" in error

    def test_rejects_empty_file(self):
        f = io.BytesIO(b"")
        ok, error = ResumeExtractionService.validate_file(f, "resume.pdf", "application/pdf")
        assert not ok
        assert "empty" in error.lower()

    def test_rejects_oversized_file(self):
        # 11 MB
        large_data = b"x" * (11 * 1024 * 1024)
        f = io.BytesIO(large_data)
        ok, error = ResumeExtractionService.validate_file(f, "resume.pdf", "application/pdf")
        assert not ok
        assert "exceeds" in error.lower()

    def test_accepts_valid_pdf(self):
        f = io.BytesIO(b"some content")
        ok, error = ResumeExtractionService.validate_file(f, "resume.pdf", "application/pdf")
        assert ok
        assert error is None

    def test_accepts_valid_docx(self):
        content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        f = io.BytesIO(b"some content")
        ok, error = ResumeExtractionService.validate_file(f, "resume.docx", content_type)
        assert ok
        assert error is None


# ---------------------------------------------------------------------------
# DOCX extraction
# ---------------------------------------------------------------------------

class TestDocxExtraction:

    def _make_docx(self, paragraphs: list[str]) -> io.BytesIO:
        """Create an in-memory DOCX with the given paragraphs."""
        from docx import Document
        doc = Document()
        for para in paragraphs:
            doc.add_paragraph(para)
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        return buf

    def test_extracts_paragraphs(self):
        buf = self._make_docx([
            "John Doe",
            "Software Engineer",
            "john@example.com",
            "Skills: Python, FastAPI",
        ])
        content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        result = ResumeExtractionService.extract_from_docx(buf)
        assert result.success is True
        assert "John Doe" in result.text
        assert "Python" in result.text

    def test_empty_docx_fails(self):
        from docx import Document
        doc = Document()
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        result = ResumeExtractionService.extract_from_docx(buf)
        assert result.success is False
        assert "no extractable text" in result.error.lower()

    def test_docx_with_table(self):
        from docx import Document
        doc = Document()
        doc.add_paragraph("Resume Header")
        table = doc.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = "Python"
        table.rows[0].cells[1].text = "5 years"
        buf = io.BytesIO()
        doc.save(buf)
        buf.seek(0)
        result = ResumeExtractionService.extract_from_docx(buf)
        assert result.success is True
        assert "Python" in result.text


# ---------------------------------------------------------------------------
# Extract dispatch
# ---------------------------------------------------------------------------

class TestExtractDispatch:

    def test_returns_failure_for_unsupported_type(self):
        buf = io.BytesIO(b"content")
        result = ResumeExtractionService.extract(buf, "file.pdf", "image/jpeg")
        assert result.success is False

    def test_returns_failure_for_empty_file(self):
        buf = io.BytesIO(b"")
        result = ResumeExtractionService.extract(buf, "file.pdf", "application/pdf")
        assert result.success is False

    def test_pdf_extraction_succeeds_with_valid_pdf(self):
        """Integration test — requires a real PDF."""
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "John Doe\nSoftware Engineer\nPython, FastAPI")
        buf = io.BytesIO(doc.tobytes())
        doc.close()

        result = ResumeExtractionService.extract(buf, "resume.pdf", "application/pdf")
        assert result.success is True
        assert "John Doe" in result.text
        assert result.metadata is not None
        assert "pages" in result.metadata
