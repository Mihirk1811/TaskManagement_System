"""Normalize user emails and enforce case-insensitive uniqueness."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("users"):
        return

    duplicate = bind.execute(
        sa.text(
            "SELECT 1 FROM users "
            "WHERE email IS NOT NULL "
            "GROUP BY lower(trim(email)) "
            "HAVING COUNT(*) > 1 "
            "LIMIT 1"
        )
    ).first()
    if duplicate is not None:
        raise RuntimeError(
            "Cannot normalize user emails: case-insensitive duplicates "
            "exist. Resolve duplicate accounts before applying this migration."
        )

    bind.execute(
        sa.text(
            "UPDATE users SET email = lower(trim(email)) "
            "WHERE email IS NOT NULL"
        )
    )

    indexes = {
        index["name"]
        for index in sa.inspect(bind).get_indexes("users")
    }
    if "uq_users_email_lower" not in indexes:
        op.create_index(
            "uq_users_email_lower",
            "users",
            [sa.text("lower(email)")],
            unique=True,
        )


def downgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("users"):
        return

    indexes = {
        index["name"]
        for index in sa.inspect(bind).get_indexes("users")
    }
    if "uq_users_email_lower" in indexes:
        op.drop_index("uq_users_email_lower", table_name="users")
