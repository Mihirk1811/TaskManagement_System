"""Add user admin roles."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    with op.batch_alter_table("users") as batch_op:
        if "is_admin" not in columns:
            batch_op.add_column(
                sa.Column(
                    "is_admin",
                    sa.Boolean(),
                    server_default=sa.false(),
                    nullable=False,
                )
            )
        if "is_super_admin" not in columns:
            batch_op.add_column(
                sa.Column(
                    "is_super_admin",
                    sa.Boolean(),
                    server_default=sa.false(),
                    nullable=False,
                )
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    with op.batch_alter_table("users") as batch_op:
        if "is_super_admin" in columns:
            batch_op.drop_column("is_super_admin")
        if "is_admin" in columns:
            batch_op.drop_column("is_admin")
