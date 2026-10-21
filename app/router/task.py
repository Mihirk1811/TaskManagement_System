
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from .. import models, schemas, oauth2, service
from ..database import get_db


router = APIRouter(
    prefix="/task",
    tags=["task"],
)


# CREATE TASK
@router.post(
    "/",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    task: schemas.taskcreate,
    db: Session = Depends(get_db),
    current_user: models.user = Depends(oauth2.get_current_user),
):
    return service.create_task(db, task)


# GET ALL TASKS
@router.get(
    "/",
    response_model=list[schemas.taskresponse],
    status_code=status.HTTP_200_OK,
)
def get_tasks(
    db: Session = Depends(get_db),
    current_user: models.user = Depends(oauth2.get_current_user),
):
    return service.get_tasks(db)


# GET TASK BY ID
@router.get(
    "/{id}",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_200_OK,
)
def get_task(
    id: int,
    db: Session = Depends(get_db),
):
    return service.get_task(db, id)


# UPDATE TASK (PUT)
@router.put(
    "/{id}",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_200_OK,
)
def update_task(
    id: int,
    task: schemas.taskupdate,
    db: Session = Depends(get_db),
    current_user: models.user = Depends(oauth2.get_current_user),
):
    return service.update_task(db, id, task)


# DELETE TASK
@router.delete(
    "/{id}",
    status_code=status.HTTP_200_OK,
)
def delete_task(
    id: int,
    db: Session = Depends(get_db),
):
    return service.delete_task(db, id)


# PARTIAL UPDATE TASK (PATCH)
@router.patch(
    "/{task_id}",
    response_model=schemas.taskresponse,
    status_code=status.HTTP_200_OK,
)
def patch_task(
    task_id: int,
    task_data: schemas.taskupdate,
    db: Session = Depends(get_db),
):
    return service.patch_task(db, task_id, task_data)
