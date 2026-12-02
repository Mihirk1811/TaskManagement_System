from contextlib import asynccontextmanager
import logging
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from .database import Base, engine, verify_database_connection
from .config import settings
from .router import admin
from app.middleware.auth_middleware import (
    authentication_middleware,
)

from .router import task
from .router import user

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
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL.rstrip("/")],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(task.router)
app.include_router(user.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Task Management API"
    }
