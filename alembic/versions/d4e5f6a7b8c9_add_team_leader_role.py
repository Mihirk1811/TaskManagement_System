"""Add team leader role."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    if "is_team_leader" not in columns:
        with op.batch_alter_table("users") as batch_op:
            batch_op.add_column(
                sa.Column(
                    "is_team_leader",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                )
            )

    users = sa.table(
        "users",
        sa.column("is_admin", sa.Boolean()),
        sa.column("is_super_admin", sa.Boolean()),
        sa.column("is_team_leader", sa.Boolean()),
    )
    op.execute(
        users.update()
        .where(users.c.is_admin.is_(True))
        .where(users.c.is_super_admin.is_(False))
        .values(is_team_leader=True)
    )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    if "is_team_leader" in columns:
        with op.batch_alter_table("users") as batch_op:
            batch_op.drop_column("is_team_leader")
