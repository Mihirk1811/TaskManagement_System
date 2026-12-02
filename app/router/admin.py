from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.orm import Session

from app import schemas
from app import service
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
    response_model=list[schemas.adminuserresponse],
)
def list_users(
    _: models.user = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return service.get_admin_users(db)


@router.get(
    "/tasks",
    response_model=list[schemas.taskresponse],
)
def list_tasks(
    current_admin: models.user = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    owner_id = None if current_admin.is_super_admin else current_admin.id
    return service.get_admin_tasks(db, owner_id=owner_id)


@router.post(
    "/tasks",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_201_CREATED,
)
def create_assigned_task(
    task_data: schemas.admin_task_create,
    background_tasks: BackgroundTasks,
    current_admin: models.user = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    task = service.create_task(
        db,
        schemas.taskcreate(
            title=task_data.title,
            description=task_data.description,
            deadline=task_data.deadline,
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
    response_model=list[schemas.taskresponse],
    status_code=status.HTTP_201_CREATED,
)
def create_task_for_everyone(
    task_data: schemas.admin_task_create_all,
    background_tasks: BackgroundTasks,
    current_admin: models.user = Depends(get_current_admin),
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
    response_model=schemas.taskresponse,
)
def assign_task(
    task_id: int,
    assignment: schemas.admin_task_assignment,
    background_tasks: BackgroundTasks,
    current_admin: models.user = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    task, changed = service.assign_admin_task(
        db,
        task_id,
        assignment.assignee_id,
        owner_id=(
            None if current_admin.is_super_admin else current_admin.id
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
    current_admin: models.user = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    owner_id = None if current_admin.is_super_admin else current_admin.id
    return service.delete_admin_task(db, task_id, owner_id=owner_id)


@router.patch(
    "/users/{user_id}/role",
    response_model=schemas.adminuserresponse,
)
def update_user_role(
    user_id: int,
    role: schemas.admin_user_role_update,
    _: models.user = Depends(get_current_super_admin),
    db: Session = Depends(get_db),
):
    return service.update_team_leader_role(db, user_id, role.role)


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_200_OK,
)
def remove_user(
    user_id: int,
    current_admin: models.user = Depends(get_current_super_admin),
    db: Session = Depends(get_db),
):
    return service.delete_user(db, user_id, acting_admin_id=current_admin.id)
