"""Add an optional task assignee."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "26d3f2945408"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("tasks"):
        return

    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if "assignee_id" not in columns:
        with op.batch_alter_table("tasks") as batch_op:
            batch_op.add_column(
                sa.Column("assignee_id", sa.Integer(), nullable=True)
            )
            batch_op.create_foreign_key(
                "fk_tasks_assignee_id_users",
                "users",
                ["assignee_id"],
                ["id"],
                ondelete="SET NULL",
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("tasks"):
        return

    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if "assignee_id" in columns:
        with op.batch_alter_table("tasks") as batch_op:
            batch_op.drop_constraint(
                "fk_tasks_assignee_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("assignee_id")
