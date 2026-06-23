class ServiceError(Exception):
    """Base exception for service-layer errors."""

    def __init__(self, message: str, details: dict | None = None):
        self.details = details or {}
        super().__init__(message)


class ValidationError(ServiceError):
    """Raised when input data fails validation."""

    def __init__(self, message: str, field: str | None = None):
        self.field = field
        super().__init__(message, {"field": field} if field else None)


class NotFoundError(ServiceError):
    """Raised when a requested entity is not found."""

    def __init__(self, model_name: str, entity_id: str | None = None):
        msg = f"{model_name} not found"
        if entity_id:
            msg += f" (id={entity_id})"
        super().__init__(msg)


class ConflictError(ServiceError):
    """Raised when a business rule prevents the operation."""

    pass


class ForbiddenError(ServiceError):
    """Raised when the operation is not allowed."""

    pass


class ExternalServiceError(ServiceError):
    """Raised when an external service (LLM, S3, etc.) fails."""

    def __init__(self, service_name: str, message: str):
        super().__init__(f"{service_name} error: {message}")
