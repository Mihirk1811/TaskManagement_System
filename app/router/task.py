from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app import schemas
from app import service
from app.database import get_db
from app.oauth2 import get_current_user, oauth2_scheme
from app.models import user


router = APIRouter(
    prefix="/task",
    tags=["Tasks"],
)


# ==================================
# CREATE TASK
# ==================================

@router.post(
    "/",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(oauth2_scheme)],
    summary="Create a personal task",
)
def create_task(
    task: schemas.taskcreate,
    current_user: user = Depends(get_current_user),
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
    response_model=list[schemas.taskresponse],
    dependencies=[Depends(oauth2_scheme)],
)
def get_tasks(
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = request.state.user_id

    return service.get_tasks(
        db=db,
        user_id=user_id,
    )


# ==================================
# GET TASK BY ID
# ==================================

@router.get(
    "/{task_id}",
    response_model=schemas.taskresponse,
    dependencies=[Depends(oauth2_scheme)],
)
def get_task(
    task_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = request.state.user_id

    return service.get_task(
        db=db,
        task_id=task_id,
        user_id=user_id,
    )


# ==================================
# UPDATE TASK (PUT)
# ==================================

@router.put(
    "/{task_id}",
    response_model=schemas.taskresponse,
    dependencies=[Depends(oauth2_scheme)],
)
def update_task(
    task_id: int,
    task_data: schemas.taskupdate,
    current_user: user = Depends(get_current_user),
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
    response_model=schemas.taskresponse,
    dependencies=[Depends(oauth2_scheme)],
    summary="Update a task or mark an assigned task complete",
)
def patch_task(
    task_id: int,
    task_data: schemas.taskupdate,
    current_user: user = Depends(get_current_user),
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

@router.delete("/{task_id}", dependencies=[Depends(oauth2_scheme)])
def delete_task(
    task_id: int,
    request: Request,
    db: Session = Depends(get_db),
):

    user_id = request.state.user_id

    return service.delete_task(
        db=db,
        task_id=task_id,
        user_id=user_id,
    )