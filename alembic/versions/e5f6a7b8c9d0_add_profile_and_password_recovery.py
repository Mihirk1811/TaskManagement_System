"""Add profile bio and single-use password reset fields."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    with op.batch_alter_table("users") as batch_op:
        if "bio" not in columns:
            batch_op.add_column(sa.Column("bio", sa.String(length=500), nullable=True))
        if "password_reset_token_hash" not in columns:
            batch_op.add_column(
                sa.Column("password_reset_token_hash", sa.String(length=64), nullable=True)
            )
        if "password_reset_expires_at" not in columns:
            batch_op.add_column(
                sa.Column(
                    "password_reset_expires_at",
                    sa.DateTime(timezone=True),
                    nullable=True,
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    with op.batch_alter_table("users") as batch_op:
        if "password_reset_expires_at" in columns:
            batch_op.drop_column("password_reset_expires_at")
        if "password_reset_token_hash" in columns:
            batch_op.drop_column("password_reset_token_hash")
        if "bio" in columns:
            batch_op.drop_column("bio")
