from sqlalchemy import Boolean, Column, DateTime, Integer, String,ForeignKey
from sqlalchemy.sql import func
from .database import Base
from sqlalchemy.orm import relationship


class task(Base):
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    owner_id=Column(Integer,ForeignKey('users.id'),nullable=False)

    owner=relationship('user',back_populates='tasks')

class user(Base):
    __tablename__='users'
    id = Column(Integer, primary_key=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String,unique=True, nullable=True)
    password = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    tasks=relationship('task',back_populates='owner')

