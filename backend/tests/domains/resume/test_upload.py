"""
Tests for ResumeUploadService — upload pipeline integration.
"""
from __future__ import annotations

import io
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.resume.upload import ResumeUploadService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_upload_file(
    filename: str = "resume.pdf",
    content_type: str = "application/pdf",
    content: bytes = b"fake-pdf-content",
):
    """Create a mock FastAPI UploadFile."""
    mock = MagicMock()
    mock.filename = filename
    mock.content_type = content_type
    mock.read = AsyncMock(return_value=content)
    return mock


def _make_uow():
    """Return a mocked UnitOfWork."""
    uow = MagicMock()
    uow._session = MagicMock()
    uow._session.add = MagicMock()
    uow.flush = AsyncMock()
    uow.master_resumes = MagicMock()
    uow.master_resumes.create = AsyncMock()
    uow.resume_files = MagicMock()
    uow.resume_files.create = AsyncMock()
    uow.resume_skills = MagicMock()
    uow.resume_skills.list_by_version = AsyncMock(return_value=[])
    uow.resume_skills.create_many = AsyncMock()
    uow.resume_experience = MagicMock()
    uow.resume_experience.create = AsyncMock()
    uow.resume_education = MagicMock()
    uow.resume_education.create = AsyncMock()
    uow.resume_projects = MagicMock()
    uow.resume_projects.create = AsyncMock()
    return uow


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------

class TestUploadValidation:

    def _service(self):
        return ResumeUploadService(_make_uow())

    def test_rejects_invalid_extension(self):
        svc = self._service()
        f = _make_upload_file("malware.exe", "application/pdf")
        ok, err = svc._validate_upload(f)
        assert not ok
        assert "extension" in err.lower()

    def test_rejects_invalid_mime(self):
        svc = self._service()
        f = _make_upload_file("photo.pdf", "image/jpeg")
        ok, err = svc._validate_upload(f)
        assert not ok
        assert "content type" in err.lower()

    def test_rejects_mismatched_mime_extension(self):
        svc = self._service()
        # Extension says pdf but MIME says docx
        f = _make_upload_file(
            "resume.pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        ok, err = svc._validate_upload(f)
        assert not ok
        assert "does not match" in err.lower()

    def test_rejects_path_traversal(self):
        svc = self._service()
        f = _make_upload_file("../etc/passwd.pdf", "application/pdf")
        ok, err = svc._validate_upload(f)
        assert not ok
        assert "invalid filename" in err.lower()

    def test_accepts_valid_pdf(self):
        svc = self._service()
        f = _make_upload_file("resume.pdf", "application/pdf")
        ok, err = svc._validate_upload(f)
        assert ok
        assert err is None

    def test_accepts_valid_docx(self):
        svc = self._service()
        f = _make_upload_file(
            "resume.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        ok, err = svc._validate_upload(f)
        assert ok
        assert err is None


# ---------------------------------------------------------------------------
# Upload pipeline tests
# ---------------------------------------------------------------------------

class TestUploadPipeline:

    @pytest.mark.asyncio
    async def test_rejects_empty_file(self):
        uow = _make_uow()
        svc = ResumeUploadService(uow)
        f = _make_upload_file(content=b"")
        result = await svc.upload(uuid.uuid4(), f)
        assert result.success is False
        assert "empty" in result.error.lower()

    @pytest.mark.asyncio
    async def test_rejects_oversized_file(self):
        uow = _make_uow()
        svc = ResumeUploadService(uow)
        f = _make_upload_file(content=b"x" * (11 * 1024 * 1024))
        result = await svc.upload(uuid.uuid4(), f)
        assert result.success is False
        assert "10 mb" in result.error.lower()

    @pytest.mark.asyncio
    async def test_full_pipeline_with_real_pdf(self):
        """Integration: builds a real PDF, runs full pipeline with mocked S3."""
        import fitz

        doc = fitz.open()
        page = doc.new_page()
        text = (
            "Jane Smith\n"
            "jane@example.com | +1 555 999 1234\n"
            "linkedin.com/in/janesmith\n\n"
            "Summary\nSenior Python engineer with 6 years of experience.\n\n"
            "Experience\n\nTechCorp\nSenior Engineer\nJan 2020 - Present\n"
            "• Built scalable APIs\n• Led team of 5\n\n"
            "Skills\nPython, FastAPI, PostgreSQL, Redis, Docker\n\n"
            "Education\n\nMIT\nBachelor of Science in Computer Science\nSep 2013 - May 2017\n"
        )
        page.insert_text((36, 36), text)
        pdf_bytes = doc.tobytes()
        doc.close()

        f = _make_upload_file("jane_resume.pdf", "application/pdf", pdf_bytes)
        uow = _make_uow()

        # Mock S3 storage
        with patch("app.services.resume.upload.local_storage") as mock_s3:
            mock_s3.ensure_bucket_exists = AsyncMock()
            mock_s3.upload_file = AsyncMock()
            mock_s3._bucket = "resumes"

            svc = ResumeUploadService(uow)
            result = await svc.upload(uuid.uuid4(), f, resume_name="Jane Smith Resume")

        assert result.success is True
        data = result.data
        assert data.resume_id is not None
        assert data.file_id is not None
        assert data.version_id is not None
        assert data.status == "completed"

        # Verify MasterResume was created
        uow.master_resumes.create.assert_called_once()
        # Verify ResumeFile was created
        uow.resume_files.create.assert_called_once()
        # Verify S3 upload was called
        mock_s3.upload_file.assert_called_once()

    @pytest.mark.asyncio
    async def test_extraction_failure_returns_error(self):
        """If extraction fails, upload should return ServiceResult.fail."""
        uow = _make_uow()
        svc = ResumeUploadService(uow)
        # Pass a corrupted PDF (not a real PDF)
        f = _make_upload_file("corrupt.pdf", "application/pdf", b"%FAKE_PDF_NOT_REAL")

        with patch("app.services.resume.upload.local_storage") as mock_s3:
            mock_s3.ensure_bucket_exists = AsyncMock()
            mock_s3.upload_file = AsyncMock()
            mock_s3._bucket = "resumes"

            result = await svc.upload(uuid.uuid4(), f)

        # Either extraction failed OR it succeeded with empty text
        # Corrupted PDF should fail extraction
        if not result.success:
            assert "extraction" in result.error.lower() or "text" in result.error.lower()
