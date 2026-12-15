from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import schemas
from app.service import service
from app.database import get_db
from app.oauth2 import get_current_user
from app.models import User


router = APIRouter(
    prefix="/task",
    tags=["Tasks"],
)


# ==================================
# CREATE TASK
# ==================================

@router.post(
    "/",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a personal task",
)
def create_task(
    task: schemas.TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.create_task(
        db=db,
        task_data=task,
        user_id=current_user.id,
        is_admin=False,
    )


# ==================================
# GET ALL TASKS
# ==================================

@router.get(
    "/",
    response_model=schemas.TaskPaginatedResponse,
)
def get_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    scope: Literal[
        "all",
        "assigned_to_me",
        "assigned_by_me",
        "dashboard_mine",
        "dashboard_team",
    ] = "all",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.get_tasks(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        scope=scope,
    )


# ==================================
# GET TASK BY ID
# ==================================

@router.get(
    "/{task_id}",
    response_model=schemas.TaskResponse,
)
def get_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.get_task(
        db=db,
        task_id=task_id,
        user_id=current_user.id,
    )


# ==================================
# UPDATE TASK (PUT)
# ==================================

@router.put(
    "/{task_id}",
    response_model=schemas.TaskResponse,
)
def update_task(
    task_id: int,
    task_data: schemas.TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.update_task(
        db=db,
        task_id=task_id,
        task_data=task_data,
        user_id=current_user.id,
        is_admin=False,
    )


# ==================================
# PATCH TASK
# ==================================

@router.patch(
    "/{task_id}",
    response_model=schemas.TaskResponse,
    summary="Update a task or mark an assigned task complete",
)
def patch_task(
    task_id: int,
    task_data: schemas.TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.patch_task(
        db=db,
        task_id=task_id,
        task_data=task_data,
        user_id=current_user.id,
        is_admin=False,
    )


# ==================================
# DELETE TASK
# ==================================

@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.delete_task(
        db=db,
        task_id=task_id,
        user_id=current_user.id,
    )