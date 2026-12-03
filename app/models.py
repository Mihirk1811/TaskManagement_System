from sqlalchemy import (
    Boolean,
    Column,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.sql import func
from .database import Base
from sqlalchemy.orm import relationship, validates


ROLE_MEMBER = "member"
ROLE_TEAM_LEADER = "team_leader"
ROLE_SUPER_ADMIN = "super_admin"


class Task(Base):
    __tablename__ = 'tasks'
    __table_args__ = (
        CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name="ck_tasks_priority",
        ),
    )

    id = Column(Integer, primary_key=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    deadline = Column(Date, nullable=True)
    priority = Column(
        String(16),
        nullable=False,
        default="medium",
        server_default="medium",
    )
    completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    owner_id=Column(Integer,ForeignKey('users.id'),nullable=False)
    assignee_id=Column(
        Integer,
        ForeignKey(
            'users.id',
            name='fk_tasks_assignee_id_users',
            ondelete='SET NULL',
        ),
        nullable=True,
    )

    owner=relationship(
        'User',
        back_populates='tasks',
        foreign_keys=[owner_id],
    )
    assignee=relationship(
        'User',
        back_populates='assigned_tasks',
        foreign_keys=[assignee_id],
    )

class User(Base):
    __tablename__='users'
    __table_args__ = (
        CheckConstraint(
            "role IN ('member', 'team_leader', 'super_admin')",
            name="ck_users_role",
        ),
    )

    id = Column(Integer, primary_key=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String,unique=True, nullable=True)
    password = Column(String, nullable=False)
    role = Column(
        String(32),
        nullable=False,
        default=ROLE_MEMBER,
        server_default=ROLE_MEMBER,
    )
    bio = Column(String(500), nullable=True)
    password_reset_token_hash = Column(String(64), nullable=True)
    password_reset_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    tasks=relationship(
        'Task',
        back_populates='owner',
        foreign_keys='Task.owner_id',
    )
    assigned_tasks=relationship(
        'Task',
        back_populates='assignee',
        foreign_keys='Task.assignee_id',
    )

    @validates("email")
    def normalize_email(self, key: str, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().lower()


Index("uq_users_email_lower", func.lower(User.email), unique=True)

