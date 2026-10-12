from fastapi import FastAPI
from .database import engine,Base
from .router import task,user
from app.middleware.request_middleware import request_tracking_middleware

Base.metadata.create_all(bind=engine)
app = FastAPI(
    title="Task Management API",
    description="Basic FastAPI project using PostgreSQL and SQLAlchemy",
    version="1.0.0"
)

app.middleware("http")(request_tracking_middleware)

app.include_router(task.router)
app.include_router(user.router)

@app.get("/")
def root():
    return {
        "message": "Welcome to Task Management API"
    }