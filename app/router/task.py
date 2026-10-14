from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import models, schemas,oauth2
from ..database import get_db

router = APIRouter(
    prefix="/task",
    tags=["task"],
)


@router.post('/', response_model=schemas.taskresponse, status_code=status.HTTP_201_CREATED)
             
def create_task(task: schemas.taskcreate, db: Session = Depends(get_db),current_user:models.user=Depends(oauth2.get_current_user)):
    owner = db.query(models.user).filter(models.user.id == task.owner_id).first()
    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"user with id {task.owner_id} not found",
        )

    new_task = models.task(
        title=task.title, 
        description=task.description,
        owner_id=task.owner_id,
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task


@router.get('/', response_model=list[schemas.taskresponse], status_code=status.HTTP_200_OK)
def get_tasks(db: Session = Depends(get_db)):
    tasks = db.query(models.task).all()
    return tasks


@router.get('/{id}', response_model=schemas.taskresponse, status_code=status.HTTP_200_OK)
def get_task(id: int, db: Session = Depends(get_db)):
    task = db.query(models.task).filter(models.task.id == id).first()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"task with id {id} not found")
    return task


@router.put('/{id}', response_model=schemas.taskresponse, status_code=status.HTTP_200_OK)
def update_task(id: int, task: schemas.taskupdate, db: Session = Depends(get_db)):
    db_task = db.query(models.task).filter(models.task.id == id).first()

    if db_task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task Not Found")

    if task.title is not None:
        db_task.title = task.title

    if task.description is not None:
        db_task.description = task.description

    if task.completed is not None:
        db_task.completed = task.completed

    db.commit()
    db.refresh(db_task)

    return db_task


@router.delete('/{id}',status_code=status.HTTP_200_OK)
def delete_task(id: int, db: Session = Depends(get_db)) -> None:
    db_task = db.query(models.task).filter(models.task.id == id).first()

    if db_task is not None:
        db.delete(db_task)
        db.commit()

    return {"message":"task deleted succesfully"}

