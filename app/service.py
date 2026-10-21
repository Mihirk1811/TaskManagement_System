
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from . import models, schemas
from .utils.password import hash_password, verify_password
from .oauth2 import create_access_token


# CREATE TASK
def create_task(db: Session, task_data: schemas.taskcreate):
    # Check whether the owner exists
    owner = (
        db.query(models.user)
        .filter(models.user.id == task_data.owner_id)
        .first()
    )

    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"user with id {task_data.owner_id} not found",
        )

    # Create task object
    new_task = models.task(
        title=task_data.title,
        description=task_data.description,
        owner_id=task_data.owner_id,
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task


# GET ALL TASKS
def get_tasks(db: Session):
    return db.query(models.task).all()


# GET TASK BY ID
def get_task(db: Session, task_id: int):
    task = (
        db.query(models.task)
        .filter(models.task.id == task_id)
        .first()
    )

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"task with id {task_id} not found",
        )

    return task


# UPDATE TASK (PUT)
def update_task(
    db: Session,
    task_id: int,
    task_data: schemas.taskupdate,
):
    db_task = (
        db.query(models.task)
        .filter(models.task.id == task_id)
        .first()
    )

    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task Not Found",
        )

    if task_data.title is not None:
        db_task.title = task_data.title

    if task_data.description is not None:
        db_task.description = task_data.description

    if task_data.completed is not None:
        db_task.completed = task_data.completed

    db.commit()
    db.refresh(db_task)

    return db_task


# DELETE TASK
def delete_task(db: Session, task_id: int):
    db_task = (
        db.query(models.task)
        .filter(models.task.id == task_id)
        .first()
    )

    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"task with id {task_id} not found",
        )

    db.delete(db_task)
    db.commit()

    return {"message": "task deleted successfully"}


# PARTIAL UPDATE TASK (PATCH)
def patch_task(
    db: Session,
    task_id: int,
    task_data: schemas.taskupdate,
):
    task = (
        db.query(models.task)
        .filter(models.task.id == task_id)
        .first()
    )

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"task with id {task_id} not found",
        )

    # Get only the fields explicitly sent by the client
    update_data = task_data.model_dump(exclude_unset=True)

    # Update the provided fields
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task


# ------------------------user -------------------

# CREATE USER
def create_user(db: Session, user_data: schemas.usercreate):
    existing_user = (
        db.query(models.user)
        .filter(models.user.email == user_data.email)
        .first()
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    new_user = models.user(
        name=user_data.name,
        email=user_data.email,
        password=hash_password(user_data.password),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# GET ALL USERS
def get_users(db: Session):
    return db.query(models.user).all()


# GET USER BY ID
def get_user(db: Session, user_id: int):
    user = (
        db.query(models.user)
        .filter(models.user.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"user with id {user_id} not found",
        )

    return user


# UPDATE USER
def update_user(
    db: Session,
    user_id: int,
    user_data: schemas.userupdate,
):
    db_user = (
        db.query(models.user)
        .filter(models.user.id == user_id)
        .first()
    )

    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="user Not Found",
        )

    existing_user = (
        db.query(models.user)
        .filter(
            models.user.email == user_data.email,
            models.user.id != user_id,
        )
        .first()
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    db_user.name = user_data.name
    db_user.email = user_data.email
    db_user.password = hash_password(user_data.password)

    db.commit()
    db.refresh(db_user)

    return db_user


# DELETE USER
def delete_user(db: Session, user_id: int):
    user = (
        db.query(models.user)
        .filter(models.user.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    task_count = (
        db.query(models.task)
        .filter(models.task.owner_id == user_id)
        .count()
    )

    if task_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete user with id {user_id} because they own "
                f"{task_count} task(s). Delete or reassign those tasks first."
            ),
        )

    db.delete(user)
    db.commit()

    return {"message": "User deleted successfully"}


# LOGIN HELPER
def login_user(email: str, password: str, db: Session):
    user = (
        db.query(models.user)
        .filter(models.user.email == email)
        .first()
    )

    if user is None or not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Email or Password",
        )

    access_token = create_access_token({"user_id": user.id})

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }
