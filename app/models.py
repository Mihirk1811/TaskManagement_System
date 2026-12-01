from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, false
from sqlalchemy.sql import func
from .database import Base
from sqlalchemy.orm import relationship


class task(Base):
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    deadline = Column(Date, nullable=True)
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
        'user',
        back_populates='tasks',
        foreign_keys=[owner_id],
    )
    assignee=relationship(
        'user',
        back_populates='assigned_tasks',
        foreign_keys=[assignee_id],
    )

class user(Base):
    __tablename__='users'
    id = Column(Integer, primary_key=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String,unique=True, nullable=True)
    password = Column(String, nullable=False)
    bio = Column(String(500), nullable=True)
    password_reset_token_hash = Column(String(64), nullable=True)
    password_reset_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_admin = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    is_team_leader = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )
    is_super_admin = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    tasks=relationship(
        'task',
        back_populates='owner',
        foreign_keys='task.owner_id',
    )
    assigned_tasks=relationship(
        'task',
        back_populates='assignee',
        foreign_keys='task.assignee_id',
    )

