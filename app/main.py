from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from .database import Base, engine, verify_database_connection
from .router import task,user
from app.middleware.auth_middleware import (
    authentication_middleware,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    verify_database_connection()
    Base.metadata.create_all(bind=engine)
    logger.info("%s startup complete", app.title)
    yield


app = FastAPI(
    title="Task Management API",
    description="Basic FastAPI project using PostgreSQL and SQLAlchemy",
    version="1.0.0",
    lifespan=lifespan,
)

app.middleware("http")(authentication_middleware)
app.include_router(task.router)
app.include_router(user.router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Task Management API"
    }
