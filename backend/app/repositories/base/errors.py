import uuid
from typing import Any


class RepositoryError(Exception):
    """Base exception for all repository-layer errors."""

    def __init__(self, message: str, original: Exception | None = None) -> None:
        self.original = original
        super().__init__(message)


class EntityNotFoundError(RepositoryError):
    """Raised when a requested entity does not exist."""

    def __init__(
        self,
        model_name: str,
        entity_id: str | uuid.UUID | None = None,
        message: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.entity_id = entity_id
        msg = message or f"{model_name} not found"
        if entity_id:
            msg += f" (id={entity_id})"
        super().__init__(msg)


class DuplicateEntityError(RepositoryError):
    """Raised when a unique constraint is violated."""

    def __init__(
        self,
        model_name: str,
        fields: dict[str, Any] | None = None,
        message: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.fields = fields or {}
        msg = message or f"{model_name} already exists"
        if self.fields:
            fields_str = ", ".join(f"{k}={v!r}" for k, v in self.fields.items())
            msg += f" ({fields_str})"
        super().__init__(msg)


class ConcurrencyError(RepositoryError):
    """Raised on deadlock, serialization failure, or optimistic lock conflict."""

    def __init__(
        self,
        message: str = "Concurrency conflict detected. Retry the operation.",
        original: Exception | None = None,
    ) -> None:
        super().__init__(message, original)


class ForeignKeyError(RepositoryError):
    """Raised when a foreign key constraint is violated."""

    def __init__(
        self,
        model_name: str,
        field: str,
        value: Any | None = None,
        message: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.field = field
        self.value = value
        msg = message or f"Foreign key violation on {model_name}.{field}"
        if value is not None:
            msg += f" (value={value!r})"
        super().__init__(msg)


class DataIntegrityError(RepositoryError):
    """Raised on CHECK constraint violations, data too long, type mismatches."""

    def __init__(
        self,
        model_name: str,
        detail: str = "",
        message: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.detail = detail
        msg = message or f"Data integrity error on {model_name}"
        if detail:
            msg += f": {detail}"
        super().__init__(msg)


class BulkOperationError(RepositoryError):
    """Raised when a bulk operation partially fails."""

    def __init__(
        self,
        model_name: str,
        succeeded: int = 0,
        failed: int = 0,
        errors: list[dict[str, Any]] | None = None,
        message: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.succeeded = succeeded
        self.failed = failed
        self.errors = errors or []
        msg = message or f"Bulk operation on {model_name}: {succeeded} succeeded, {failed} failed"
        super().__init__(msg)
