"""Reusable Alembic operations for audit columns.

Adds created_by / updated_by columns to tables that need
application-level audit tracking.
"""

from typing import Optional

from alembic import op
import sqlalchemy as sa


def add_created_by_column(
    table_name: str,
    batch: bool = False,
) -> None:
    """Add created_by VARCHAR column to an existing table.

    Args:
        table_name: The table to alter.
        batch: Use batch mode for reduced locking.
    """
    if batch:
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "created_by",
                    sa.String(50),
                    nullable=True,
                    server_default=None,
                )
            )
    else:
        op.add_column(
            table_name,
            sa.Column(
                "created_by",
                sa.String(50),
                nullable=True,
            ),
        )


def add_updated_by_column(
    table_name: str,
    batch: bool = False,
) -> None:
    """Add updated_by VARCHAR column to an existing table.

    Args:
        table_name: The table to alter.
        batch: Use batch mode for reduced locking.
    """
    if batch:
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "updated_by",
                    sa.String(50),
                    nullable=True,
                    server_default=None,
                )
            )
    else:
        op.add_column(
            table_name,
            sa.Column(
                "updated_by",
                sa.String(50),
                nullable=True,
            ),
        )


def add_audit_columns(
    table_name: str,
    batch: bool = False,
) -> None:
    """Add both created_by and updated_by columns.

    Args:
        table_name: The table to alter.
        batch: Use batch mode for reduced locking.
    """
    add_created_by_column(table_name, batch=batch)
    add_updated_by_column(table_name, batch=batch)
