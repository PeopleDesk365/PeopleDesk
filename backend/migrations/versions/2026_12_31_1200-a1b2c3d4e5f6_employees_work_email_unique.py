"""employees work_email unique globally

Revision ID: a1b2c3d4e5f6
Revises: 69fd7a1d6b66
Create Date: 2026-12-31 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "69fd7a1d6b66"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_employees_lower_work_email",
        "employees",
        [sa.literal_column("lower(work_email)")],
        unique=True,
        postgresql_where=sa.text("work_email IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_employees_lower_work_email", table_name="employees")