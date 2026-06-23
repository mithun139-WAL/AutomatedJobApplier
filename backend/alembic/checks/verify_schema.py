"""
Schema verification script for CI/CD pipeline.

Compares the actual database schema against the SQLAlchemy model metadata.
Exits with code 1 if drift is detected.

Usage:
    python -m alembic.checks.verify_schema
"""

import sys
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import MetaData, create_engine, inspect


def get_database_metadata(url: str) -> MetaData:
    """Reflect the current database schema."""
    engine = create_engine(url)
    metadata = MetaData()
    metadata.reflect(bind=engine)
    return metadata


def get_model_metadata() -> MetaData:
    """Get metadata from SQLAlchemy models."""
    from app.core.base import Base
    return Base.metadata


def verify_no_drift(db_url: str) -> list[str]:
    """Compare model metadata to database schema. Return list of drifts."""
    drifts: list[str] = []
    db_meta = get_database_metadata(db_url)
    model_meta = get_model_metadata()

    model_table_names = set(model_meta.tables.keys())
    db_table_names = set(db_meta.tables.keys())

    # Check for missing tables in DB
    missing_tables = model_table_names - db_table_names
    for t in sorted(missing_tables):
        drifts.append(f"MISSING TABLE: {t} exists in models but not in database")

    # Check for extra tables in DB
    extra_tables = db_table_names - model_table_names
    for t in sorted(extra_tables):
        if t.startswith("alembic_"):
            continue
        drifts.append(f"EXTRA TABLE: {t} exists in database but not in models")

    # Check column-level drift for matching tables
    common_tables = model_table_names & db_table_names
    inspector = inspect(
        create_engine(db_url)
    )

    for table_name in sorted(common_tables):
        model_columns = {
            col.name: col for col in model_meta.tables[table_name].columns
        }
        db_columns = {
            col["name"]: col
            for col in inspector.get_columns(table_name)
        }

        model_col_names = set(model_columns.keys())
        db_col_names = set(db_columns.keys())

        missing_cols = model_col_names - db_col_names
        for c in sorted(missing_cols):
            drifts.append(
                f"MISSING COLUMN: {table_name}.{c} exists in model but not in DB"
            )

        extra_cols = db_col_names - model_col_names
        for c in sorted(extra_cols):
            drifts.append(
                f"EXTRA COLUMN: {table_name}.{c} exists in DB but not in model"
            )

        # Check type drift for common columns
        for col_name in model_col_names & db_col_names:
            model_col = model_columns[col_name]
            db_col_info = db_columns[col_name]
            model_type_str = str(model_col.type).lower()
            db_type_str = str(db_col_info["type"]).lower()

            # Normalize and compare
            if _types_differ(model_type_str, db_type_str):
                drifts.append(
                    f"TYPE MISMATCH: {table_name}.{col_name} "
                    f"model={model_type_str} db={db_type_str}"
                )

    return drifts


def _types_differ(model_type: str, db_type: str) -> bool:
    """Check if two type representations differ meaningfully."""
    if model_type == db_type:
        return False

    # UUID mappings
    if "uuid" in model_type and "uuid" in db_type:
        return False

    # JSONB / JSON
    if "json" in model_type and "json" in db_type:
        return False

    # ARRAY(text) vs text[]
    if "array" in model_type and "[]" in db_type:
        return False
    if "[]" in model_type and "array" in db_type:
        return False

    # VARCHAR vs VARCHAR(255)
    if model_type.startswith("varchar") and db_type.startswith("varchar"):
        return False

    return True


def main() -> None:
    """Run schema verification and exit with appropriate code."""
    import os

    db_url = os.environ.get(
        "DATABASE_URL_SYNC",
        "postgresql://postgres:postgres@localhost:5432/jobsearch_db",
    )

    drifts = verify_no_drift(db_url)

    if drifts:
        print("SCHEMA DRIFT DETECTED:")
        for d in drifts:
            print(f"  ⚠  {d}")
        sys.exit(1)
    else:
        print("✅ Schema verification passed — no drift detected.")
        sys.exit(0)


if __name__ == "__main__":
    main()
