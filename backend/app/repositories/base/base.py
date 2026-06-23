from __future__ import annotations

from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


class AbstractRepository(Generic[T]):
    """
    Generic abstract repository over model type T.

    All domain repositories inherit from this.
    T is the SQLAlchemy model class (e.g., User, Job, Application).
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.model: type[T] = self._infer_model()

    def _infer_model(self) -> type[T]:
        for cls in type(self).__mro__:
            for attr_name in dir(cls):
                attr = getattr(cls, attr_name, None)
                if isinstance(attr, type) and hasattr(attr, "__tablename__"):
                    return attr
        raise TypeError(
            f"Cannot infer model for {type(self).__name__}. "
            f"Set {type(self).__name__}.model explicitly."
        )
