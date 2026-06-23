from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import BinaryIO

import fitz  # PyMuPDF
import pdfminer.high_level
from docx import Document as DocxDocument

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Result of text extraction from a file."""
    success: bool
    text: str = ""
    metadata: dict | None = None
    error: str | None = None


class ResumeExtractionService:
    """Extract text from PDF and DOCX files."""

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    ALLOWED_MIME_TYPES = {
        "application/pdf": "pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    }
    ALLOWED_EXTENSIONS = {".pdf", ".docx"}

    @classmethod
    def validate_file(cls, file_obj: BinaryIO, filename: str, content_type: str) -> tuple[bool, str | None]:
        """Validate file before extraction."""
        # Check extension
        ext = "." + filename.lower().split(".")[-1] if "." in filename else ""
        if ext not in cls.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file extension: {ext}. Allowed: {cls.ALLOWED_EXTENSIONS}"

        # Check MIME type
        if content_type not in cls.ALLOWED_MIME_TYPES:
            return False, f"Unsupported MIME type: {content_type}. Allowed: {list(cls.ALLOWED_MIME_TYPES.keys())}"

        # Check file size (seek to end)
        file_obj.seek(0, 2)  # Seek to end
        size = file_obj.tell()
        file_obj.seek(0)  # Reset to start

        if size > cls.MAX_FILE_SIZE:
            return False, f"File size {size} bytes exceeds maximum {cls.MAX_FILE_SIZE} bytes (10 MB)"

        if size == 0:
            return False, "File is empty"

        return True, None

    @classmethod
    def extract_from_pdf_pymupdf(cls, file_obj: BinaryIO) -> ExtractionResult:
        """Extract text using PyMuPDF (preferred)."""
        try:
            file_obj.seek(0)
            doc = fitz.open(stream=file_obj.read(), filetype="pdf")

            if doc.is_encrypted:
                return ExtractionResult(
                    success=False,
                    error="PDF is encrypted and cannot be processed"
                )

            text_parts = []
            metadata = {"pages": len(doc), "extractor": "pymupdf"}

            for page_num, page in enumerate(doc):
                text = page.get_text()
                if text.strip():
                    text_parts.append(text)

            doc.close()

            full_text = "\n\n".join(text_parts).strip()

            if not full_text:
                return ExtractionResult(
                    success=False,
                    error="PDF contains no extractable text (may be scanned/image-based)"
                )

            return ExtractionResult(
                success=True,
                text=full_text,
                metadata=metadata
            )

        except Exception as e:
            logger.exception("PyMuPDF extraction failed")
            return ExtractionResult(success=False, error=f"PyMuPDF extraction failed: {str(e)}")

    @classmethod
    def extract_from_pdf_pdfminer(cls, file_obj: BinaryIO) -> ExtractionResult:
        """Extract text using pdfminer.six (fallback)."""
        try:
            file_obj.seek(0)
            text = pdfminer.high_level.extract_text(file_obj)

            if not text.strip():
                return ExtractionResult(
                    success=False,
                    error="pdfminer extracted no text (may be scanned/image-based)"
                )

            metadata = {"extractor": "pdfminer"}

            return ExtractionResult(
                success=True,
                text=text.strip(),
                metadata=metadata
            )

        except Exception as e:
            logger.exception("pdfminer extraction failed")
            return ExtractionResult(success=False, error=f"pdfminer extraction failed: {str(e)}")

    @classmethod
    def extract_from_docx(cls, file_obj: BinaryIO) -> ExtractionResult:
        """Extract text from DOCX using python-docx."""
        try:
            file_obj.seek(0)
            doc = DocxDocument(file_obj)

            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)

            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        text_parts.append(" | ".join(row_text))

            full_text = "\n\n".join(text_parts).strip()

            if not full_text:
                return ExtractionResult(
                    success=False,
                    error="DOCX contains no extractable text"
                )

            metadata = {
                "extractor": "python-docx",
                "paragraphs": len(doc.paragraphs),
                "tables": len(doc.tables)
            }

            return ExtractionResult(
                success=True,
                text=full_text,
                metadata=metadata
            )

        except Exception as e:
            logger.exception("DOCX extraction failed")
            return ExtractionResult(success=False, error=f"DOCX extraction failed: {str(e)}")

    @classmethod
    def extract(cls, file_obj: BinaryIO, filename: str, content_type: str) -> ExtractionResult:
        """Main extraction entry point with fallback."""
        # Validate first
        valid, error = cls.validate_file(file_obj, filename, content_type)
        if not valid:
            return ExtractionResult(success=False, error=error)

        file_type = cls.ALLOWED_MIME_TYPES.get(content_type)

        if file_type == "pdf":
            # Try PyMuPDF first
            result = cls.extract_from_pdf_pymupdf(file_obj)
            if result.success:
                return result

            logger.warning("PyMuPDF failed, trying pdfminer fallback: %s", result.error)
            # Fallback to pdfminer
            return cls.extract_from_pdf_pdfminer(file_obj)

        elif file_type == "docx":
            return cls.extract_from_docx(file_obj)

        return ExtractionResult(success=False, error=f"Unsupported file type: {content_type}")
