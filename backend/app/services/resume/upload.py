from __future__ import annotations

import io
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import UploadFile

from app.domains.resume.models import MasterResume, ResumeFile, ResumeVersion
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult
from app.services.resume.extraction import ResumeExtractionService
from app.services.resume.parser import ResumeParserService
from app.services.resume.population import ResumeStructuredDataService
from app.services.storage.s3 import s3_storage

logger = logging.getLogger(__name__)


@dataclass
class UploadResult:
    resume_id: uuid.UUID
    file_id: uuid.UUID
    version_id: uuid.UUID
    status: str
    message: str


class ResumeUploadService(AbstractService):
    """
    Orchestrates the complete resume upload pipeline:

    UploadFile
        → validate
        → store in MinIO
        → create ResumeFile record
        → create MasterResume
        → extract text
        → parse structured data
        → create ResumeVersion (job_id=None, base version)
        → populate structured tables
        → return UploadResult
    """

    MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
    ALLOWED_MIME_TYPES = {
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    }
    ALLOWED_EXTENSIONS = {"pdf", "docx"}

    # ------------------------------------------------------------------
    # Security validation
    # ------------------------------------------------------------------

    def _validate_upload(self, file: UploadFile) -> tuple[bool, str | None]:
        """Backend-side validation of the uploaded file."""
        filename = file.filename or ""
        ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

        if ext not in self.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file extension '.{ext}'. Allowed: pdf, docx"

        content_type = (file.content_type or "").split(";")[0].strip()
        if content_type not in self.ALLOWED_MIME_TYPES:
            return False, (
                f"Unsupported content type '{content_type}'. "
                f"Allowed: {', '.join(self.ALLOWED_MIME_TYPES)}"
            )

        # Cross-check extension and MIME type
        declared_type = self.ALLOWED_MIME_TYPES.get(content_type)
        if declared_type and declared_type != ext:
            return False, (
                f"File extension '.{ext}' does not match content type '{content_type}'"
            )

        # Path traversal guard
        if ".." in filename or "/" in filename or "\\" in filename:
            return False, "Invalid filename"

        return True, None

    # ------------------------------------------------------------------
    # Main upload handler
    # ------------------------------------------------------------------

    async def upload(
        self,
        user_id: uuid.UUID,
        file: UploadFile,
        resume_name: str | None = None,
    ) -> ServiceResult[UploadResult]:
        """
        Full upload pipeline. Everything inside a single UoW transaction.
        If any step fails, the entire operation is rolled back.
        """
        filename = file.filename or "resume"
        content_type = (file.content_type or "application/pdf").split(";")[0].strip()

        # 1. Validate
        ok, error = self._validate_upload(file)
        if not ok:
            return ServiceResult.fail(error)

        # 2. Read file bytes (enforce size limit)
        raw_bytes = await file.read()
        if len(raw_bytes) == 0:
            return ServiceResult.fail("Uploaded file is empty")
        if len(raw_bytes) > self.MAX_FILE_SIZE_BYTES:
            return ServiceResult.fail(
                f"File size {len(raw_bytes):,} bytes exceeds 10 MB limit"
            )

        file_obj = io.BytesIO(raw_bytes)

        # 3. Extract text (before S3 upload, so failed extraction doesn't
        #    leave orphan files)
        logger.info("Extracting text from '%s' (%d bytes)", filename, len(raw_bytes))
        extraction = ResumeExtractionService.extract(file_obj, filename, content_type)
        if not extraction.success:
            return ServiceResult.fail(f"Text extraction failed: {extraction.error}")

        extracted_text = extraction.text
        extraction_meta = extraction.metadata or {}
        logger.info(
            "Extraction succeeded: %d chars, metadata=%s",
            len(extracted_text), extraction_meta,
        )

        # 4. Upload to MinIO
        file_type = self.ALLOWED_MIME_TYPES[content_type]
        user_prefix = str(user_id)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        object_key = f"{user_prefix}/{timestamp}_{unique_id}.{file_type}"

        try:
            await s3_storage.ensure_bucket_exists()
            file_obj.seek(0)
            await s3_storage.upload_file(file_obj, object_key, content_type)
            logger.info("Uploaded to MinIO: bucket=%s key=%s", s3_storage._bucket, object_key)
        except Exception as exc:
            logger.exception("MinIO upload failed")
            return ServiceResult.fail(f"File storage failed: {str(exc)}")

        # 5. Create MasterResume
        display_name = (
            resume_name
            or filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
        )
        master = MasterResume(
            user_id=user_id,
            name=display_name[:255],
            is_default=False,
            raw_text=extracted_text,
            parsing_status="processing",
        )
        await self._uow.master_resumes.create(master)
        await self._uow.flush()

        # 6. Create ResumeFile record
        resume_file = ResumeFile(
            resume_id=master.id,
            file_type=file_type,
            s3_bucket=s3_storage._bucket,
            s3_key=object_key,
            file_size=len(raw_bytes),
            mime_type=content_type,
            is_primary=True,
        )
        await self._uow.resume_files.create(resume_file)
        await self._uow.flush()

        # 7. Parse structured data
        logger.info("Parsing resume %s", master.id)
        parsed = ResumeParserService.parse(extracted_text)
        content_json = ResumeParserService.to_content_json(parsed)

        # 8. Build a markdown representation from extracted text
        content_markdown = f"# {display_name}\n\n{extracted_text}"

        # Update MasterResume with parsed content
        master.content_markdown = content_markdown
        master.content_json = content_json

        # 9. Create base ResumeVersion (job_id=None = generic/untailored)
        version = ResumeVersion(
            master_resume_id=master.id,
            job_id=None,
            version_number=1,
            status="draft",
            content_markdown=content_markdown,
            content_json=content_json,
        )
        self._uow._session.add(version)
        await self._uow.flush()

        # 10. Populate structured tables
        pop_service = ResumeStructuredDataService(self._uow)
        pop_result = await pop_service.populate(version, parsed)
        if not pop_result.success:
            logger.error("Structured data population failed: %s", pop_result.error)
            # Non-fatal — we still have raw_text. Mark as completed anyway.

        # 11. Mark parsing as completed
        master.parsing_status = "completed"
        master.parsed_at = datetime.now(timezone.utc)

        logger.info(
            "Resume upload complete: master=%s version=%s file=%s",
            master.id, version.id, resume_file.id,
        )

        event = DomainEvent(
            aggregate_id=str(master.id),
            event_type="ResumeUploaded",
            payload={
                "user_id": str(user_id),
                "file_id": str(resume_file.id),
                "version_id": str(version.id),
                "file_type": file_type,
                "skills_count": len(parsed.skills),
                "experience_count": len(parsed.experience),
                "education_count": len(parsed.education),
            },
        )

        result = UploadResult(
            resume_id=master.id,
            file_id=resume_file.id,
            version_id=version.id,
            status="completed",
            message=(
                f"Parsed {len(parsed.skills)} skills, "
                f"{len(parsed.experience)} experience entries, "
                f"{len(parsed.education)} education entries."
            ),
        )
        return ServiceResult.ok(result, events=[event])
