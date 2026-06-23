"""Reusable Alembic operations for index management.

Provides helpers for:
  - Concurrent index creation (production-safe)
  - GIN index creation (for JSONB, ARRAY, full-text search)
  - Partial index creation (soft delete aware)
  - Safe index dropping
"""

from typing import Optional

from alembic import op
import sqlalchemy as sa


def create_concurrent_index(
    index_name: str,
    table_name: str,
    columns: list[str],
    unique: bool = False,
    using: str = "btree",
    where: Optional[str] = None,
    concurrently: bool = True,
) -> None:
    """Create an index with CONCURRENTLY for production safety.

    Args:
        index_name: Name of the index.
        table_name: Table to index.
        columns: Column names to include.
        unique: Whether this is a UNIQUE index.
        using: Index type (btree, gin, gist, brin, hash).
        where: Partial index condition (e.g., "deleted_at IS NULL").
        concurrently: Use CONCURRENTLY (default True for production safety).
    """
    unique_clause = "UNIQUE " if unique else ""
    concurrent_clause = "CONCURRENTLY " if concurrently else ""
    where_clause = f" WHERE {where}" if where else ""

    stmt = (
        f"CREATE {unique_clause}INDEX {concurrent_clause}IF NOT EXISTS {index_name} "
        f"ON {table_name} USING {using} ({', '.join(columns)})"
        f"{where_clause}"
    )
    op.execute(sa.text(stmt))


def create_gin_index(
    index_name: str,
    table_name: str,
    column: str,
    ops: Optional[str] = None,
    where: Optional[str] = None,
) -> None:
    """Create a GIN index for JSONB, ARRAY, or full-text search columns.

    Args:
        index_name: Name of the index.
        table_name: Table to index.
        column: Column to index.
        ops: GIN operator class (e.g., 'gin_trgm_ops' for trigram).
        where: Partial index condition.
    """
    ops_clause = f" {ops}" if ops else ""
    where_clause = f" WHERE {where}" if where else ""

    stmt = (
        f"CREATE INDEX IF NOT EXISTS {index_name} "
        f"ON {table_name} USING GIN ({column}{ops_clause})"
        f"{where_clause}"
    )
    op.execute(sa.text(stmt))


def create_brin_index(
    index_name: str,
    table_name: str,
    column: str,
    pages_per_range: int = 32,
) -> None:
    """Create a BRIN index for large append-only tables (audit_logs, etc.).

    Args:
        index_name: Name of the index.
        table_name: Table to index.
        column: Column to index (typically a timestamp column).
        pages_per_range: Number of pages per BRIN range (default 32).
    """
    stmt = (
        f"CREATE INDEX IF NOT EXISTS {index_name} "
        f"ON {table_name} USING BRIN ({column}) "
        f"WITH (pages_per_range = {pages_per_range})"
    )
    op.execute(sa.text(stmt))


def drop_index_safe(
    index_name: str,
    table_name: str,
    concurrently: bool = True,
) -> None:
    """Drop an index safely with CONCURRENTLY.

    Args:
        index_name: Name of the index to drop.
        table_name: Table the index is on (for logging).
        concurrently: Use CONCURRENTLY (default True).
    """
    concurrent_clause = "CONCURRENTLY " if concurrently else ""
    stmt = f"DROP INDEX {concurrent_clause}IF EXISTS {index_name}"
    op.execute(sa.text(stmt))
