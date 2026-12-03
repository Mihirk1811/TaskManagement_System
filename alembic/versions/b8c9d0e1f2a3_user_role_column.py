"""Replace user role flags with a role column."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    if "role" not in columns:
        with op.batch_alter_table("users") as batch_op:
            batch_op.add_column(
                sa.Column("role", sa.String(length=32), nullable=True),
            )

    bind.execute(
        sa.text(
            "UPDATE users SET role = CASE "
            "WHEN is_super_admin IS TRUE THEN 'super_admin' "
            "WHEN is_team_leader IS TRUE OR is_admin IS TRUE "
            "THEN 'team_leader' "
            "ELSE 'member' END"
        )
    )
    check_constraints = {
        constraint["name"]
        for constraint in sa.inspect(bind).get_check_constraints("users")
    }
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=32),
            nullable=False,
            server_default=sa.text("'member'"),
        )
        if "ck_users_role" not in check_constraints:
            batch_op.create_check_constraint(
                "ck_users_role",
                "role IN ('member', 'team_leader', 'super_admin')",
            )
        for column in ("is_admin", "is_team_leader", "is_super_admin"):
            if column in columns:
                batch_op.drop_column(column)

    _ensure_email_lower_index()


def downgrade() -> None:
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
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
        if "is_team_leader" not in columns:
            batch_op.add_column(
                sa.Column(
                    "is_team_leader",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
        if "is_super_admin" not in columns:
            batch_op.add_column(
                sa.Column(
                    "is_super_admin",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )

    bind.execute(
        sa.text(
            "UPDATE users SET "
            "is_admin = role IN ('team_leader', 'super_admin'), "
            "is_team_leader = role = 'team_leader', "
            "is_super_admin = role = 'super_admin'"
        )
    )

    columns = {column["name"] for column in sa.inspect(bind).get_columns("users")}
    check_constraints = {
        constraint["name"]
        for constraint in sa.inspect(bind).get_check_constraints("users")
    }
    with op.batch_alter_table("users") as batch_op:
        if "ck_users_role" in check_constraints:
            batch_op.drop_constraint("ck_users_role", type_="check")
        if "role" in columns:
            batch_op.drop_column("role")

    _ensure_email_lower_index()


def _ensure_email_lower_index() -> None:
    bind = op.get_bind()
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
