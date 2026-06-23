"""Reusable Alembic operations for soft delete columns."""

from typing import Optional

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


def add_soft_delete_column(
    table_name: str,
    column_name: str = "deleted_at",
    nullable: bool = True,
    batch: bool = False,
) -> None:
    """Add a soft delete timestamp column to an existing table.

    Default behavior: column is nullable (NULL = not deleted).
    For large tables, run as a separate migration with batch mode.

    Args:
        table_name: The table to alter.
        column_name: Default 'deleted_at'.
        nullable: Whether the column allows NULLs.
        batch: Use batch mode for large tables (reduced locking).
    """
    if batch:
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.add_column(
                sa.Column(
                    column_name,
                    sa.DateTime(timezone=True),
                    nullable=nullable,
                )
            )
    else:
        op.add_column(
            table_name,
            sa.Column(
                column_name,
                sa.DateTime(timezone=True),
                nullable=nullable,
            ),
        )


def create_soft_delete_index(
    table_name: str,
    column_name: str = "deleted_at",
    index_name: Optional[str] = None,
    concurrently: bool = False,
) -> None:
    """Create a partial index on the soft delete column.

    Partial index only includes active (non-deleted) rows,
    keeping it small and fast.

    Args:
        table_name: The table to index.
        column_name: Default 'deleted_at'.
        index_name: Custom index name. Auto-generated if None.
        concurrently: Use CONCURRENTLY for production tables.
    """
    index_name = index_name or f"idx_{table_name}_active"
    stmt = "CREATE{concurrent} INDEX IF NOT EXISTS {index} ON {table} ({col}) WHERE {col} IS NULL".format(
        concurrent=" CONCURRENTLY" if concurrently else "",
        index=index_name,
        table=table_name,
        col=column_name,
    )
    op.execute(sa.text(stmt))
