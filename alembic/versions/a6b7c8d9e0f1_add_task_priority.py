"""Add task priority."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a6b7c8d9e0f1"
down_revision: Union[str, Sequence[str], None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("tasks"):
        return

    columns = {column["name"] for column in inspector.get_columns("tasks")}
    constraints = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("tasks")
    }

    with op.batch_alter_table("tasks") as batch_op:
        if "priority" not in columns:
            batch_op.add_column(
                sa.Column(
                    "priority",
                    sa.String(length=16),
                    nullable=False,
                    server_default="medium",
                )
            )
        if "ck_tasks_priority" not in constraints:
            batch_op.create_check_constraint(
                "ck_tasks_priority",
                "priority IN ('low', 'medium', 'high')",
            )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("tasks"):
        return

    columns = {column["name"] for column in inspector.get_columns("tasks")}
    constraints = {
        constraint["name"]
        for constraint in inspector.get_check_constraints("tasks")
    }

    if "priority" in columns or "ck_tasks_priority" in constraints:
        with op.batch_alter_table("tasks") as batch_op:
            if "ck_tasks_priority" in constraints:
                batch_op.drop_constraint("ck_tasks_priority", type_="check")
            if "priority" in columns:
                batch_op.drop_column("priority")
