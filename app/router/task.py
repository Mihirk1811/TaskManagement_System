from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app import schemas, service
from app.database import get_db
from app.oauth2 import optional_oauth2_scheme, oauth2_scheme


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
)
def create_task(
    task: schemas.taskcreate,
    request: Request,
    db: Session = Depends(get_db),
):

    user_id = request.state.user_id

    return service.create_task(
        db=db,
        task_data=task,
        user_id=user_id,
    )


# ==================================
# GET ALL TASKS
# ==================================

@router.get(
    "/",
    response_model=list[schemas.taskresponse],
    dependencies=[Depends(optional_oauth2_scheme)],
)
def get_tasks(
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)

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
    dependencies=[Depends(optional_oauth2_scheme)],
)
def get_task(
    task_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)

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
    request: Request,
    db: Session = Depends(get_db),
):

    user_id = request.state.user_id

    return service.update_task(
        db=db,
        task_id=task_id,
        task_data=task_data,
        user_id=user_id,
    )


# ==================================
# PATCH TASK
# ==================================

@router.patch(
    "/{task_id}",
    response_model=schemas.taskresponse,
    dependencies=[Depends(oauth2_scheme)],
)
def patch_task(
    task_id: int,
    task_data: schemas.taskupdate,
    request: Request,
    db: Session = Depends(get_db),
):

    user_id = request.state.user_id

    return service.patch_task(
        db=db,
        task_id=task_id,
        task_data=task_data,
        user_id=user_id,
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