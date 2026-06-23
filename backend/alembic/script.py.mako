"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision}
Create Date: ${create_date}

Migration Type: ${migration_type}
Risk Level: ${risk_level}
Estimated Duration: ${estimated_duration}
Tables Affected: ${tables_affected}
Requires Application Change: ${requires_app_change}
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '${up_revision}'
down_revision: Union[str, None] = '${down_revision}'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
