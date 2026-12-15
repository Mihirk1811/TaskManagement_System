from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app import schemas
from app.service import service
from app.database import get_db
from app.oauth2 import get_current_admin, get_current_super_admin
from app.tasks.email_tasks import queue_task_assignment_email
from app import models


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


@router.get(
    "/users",
    response_model=schemas.UserPaginatedResponse,
)
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return service.get_admin_users(db, page=page, page_size=page_size)


@router.get(
    "/tasks",
    response_model=schemas.TaskPaginatedResponse,
)
def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_admin: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    owner_id = (
        None
        if current_admin.role == models.ROLE_SUPER_ADMIN
        else current_admin.id
    )
    return service.get_admin_tasks(
        db,
        owner_id=owner_id,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/tasks",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_assigned_task(
    task_data: schemas.AdminTaskCreate,
    background_tasks: BackgroundTasks,
    current_admin: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    task = service.create_task(
        db,
        schemas.TaskCreate(
            title=task_data.title,
            description=task_data.description,
            deadline=task_data.deadline,
            priority=task_data.priority,
            assignee_id=task_data.assignee_id,
        ),
        user_id=current_admin.id,
        is_admin=True,
    )
    background_tasks.add_task(
        queue_task_assignment_email,
        recipient_email=task.assignee.email,
        recipient_name=task.assignee.name,
        task_title=task.title,
        assigned_by=current_admin.name,
        deadline=task.deadline.isoformat() if task.deadline else None,
    )
    return task


@router.post(
    "/tasks/assign-all",
    response_model=list[schemas.TaskResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task_for_everyone(
    task_data: schemas.AdminTaskCreateAll,
    background_tasks: BackgroundTasks,
    current_admin: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    tasks = service.create_admin_tasks_for_all(
        db,
        task_data,
        owner_id=current_admin.id,
    )
    for task in tasks:
        background_tasks.add_task(
            queue_task_assignment_email,
            recipient_email=task.assignee.email,
            recipient_name=task.assignee.name,
            task_title=task.title,
            assigned_by=current_admin.name,
            deadline=task.deadline.isoformat() if task.deadline else None,
        )
    return tasks


@router.patch(
    "/tasks/{task_id}/assignee",
    response_model=schemas.TaskResponse,
)
def assign_task(
    task_id: int,
    assignment: schemas.AdminTaskAssignment,
    background_tasks: BackgroundTasks,
    current_admin: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    task, changed = service.assign_admin_task(
        db,
        task_id,
        assignment.assignee_id,
        owner_id=(
            None
            if current_admin.role == models.ROLE_SUPER_ADMIN
            else current_admin.id
        ),
    )
    if changed and task.assignee is not None:
        background_tasks.add_task(
            queue_task_assignment_email,
            recipient_email=task.assignee.email,
            recipient_name=task.assignee.name,
            task_title=task.title,
            assigned_by=current_admin.name,
            deadline=task.deadline.isoformat() if task.deadline else None,
        )
    return task


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_200_OK,
)
def delete_task(
    task_id: int,
    current_admin: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    owner_id = (
        None
        if current_admin.role == models.ROLE_SUPER_ADMIN
        else current_admin.id
    )
    return service.delete_admin_task(db, task_id, owner_id=owner_id)


@router.patch(
    "/users/{user_id}/role",
    response_model=schemas.AdminUserResponse,
)
def update_user_role(
    user_id: int,
    role: schemas.AdminUserRoleUpdate,
    _: models.User = Depends(get_current_super_admin),
    db: Session = Depends(get_db),
):
    return service.update_team_leader_role(db, user_id, role.role)


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_200_OK,
)
def remove_user(
    user_id: int,
    current_admin: models.User = Depends(get_current_super_admin),
    db: Session = Depends(get_db),
):
    return service.delete_user(db, user_id, acting_admin_id=current_admin.id)
