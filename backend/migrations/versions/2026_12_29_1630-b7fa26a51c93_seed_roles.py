"""Create and seed the global roles table."""

import sqlalchemy as sa
from alembic import op

revision = "b7fa26a51c93"
down_revision = "69fd7a1d6b66"
branch_labels = None
depends_on = None


def upgrade() -> None:
    roles = op.create_table(
        "roles",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("uuidv7()"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint("name", name=op.f("uq_roles_name")),
    )
    op.bulk_insert(roles, [{"name": "owner"}, {"name": "hr_admin"}, {"name": "employee"}])
    op.execute("GRANT SELECT ON roles TO peopledesk_app")


def downgrade() -> None:
    op.drop_table("roles")
