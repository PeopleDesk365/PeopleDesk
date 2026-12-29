"""Link each existing user to the seeded role with the same name."""

from alembic import op

revision = "f2c3450d8b11"
down_revision = "b7fa26a51c93"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE users ADD COLUMN role_id UUID")
    op.execute("UPDATE users AS u SET role_id = r.id FROM roles AS r WHERE r.name = u.role")
    # A missing match fails here, before the old column is dropped.
    op.execute("ALTER TABLE users ALTER COLUMN role_id SET NOT NULL")
    op.execute(
        "ALTER TABLE users ADD CONSTRAINT fk_users_role_id_roles "
        "FOREIGN KEY (role_id) REFERENCES roles(id)"
    )
    op.execute("ALTER TABLE users DROP COLUMN role")


def downgrade() -> None:
    op.execute("ALTER TABLE users ADD COLUMN role VARCHAR(8)")
    op.execute("UPDATE users AS u SET role = r.name FROM roles AS r WHERE r.id = u.role_id")
    op.execute("ALTER TABLE users ALTER COLUMN role SET NOT NULL")
    op.execute(
        "ALTER TABLE users ADD CONSTRAINT ck_users_user_role "
        "CHECK (role IN ('owner', 'hr_admin', 'employee'))"
    )
    op.execute("ALTER TABLE users DROP COLUMN role_id")
