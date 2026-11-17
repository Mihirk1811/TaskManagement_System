import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from . import models, schemas
from .utils.password import hash_password, verify_password
from .oauth2 import create_access_token

# Redis cache functions                                 

from .cache.task_cache import (
    get_cached_task,
    set_cached_task,
    delete_cached_task,
)
from .cache.user_cache import (
    get_cached_users,
    set_cached_users,
    get_cached_user,
    set_cached_user,
    delete_cached_user,
)

logger = logging.getLogger(__name__)


# ==========================================================
# TASK SERVICES
# ==========================================================


# CREATE TASK
def create_task(
    db: Session,
    task_data: schemas.taskcreate,
    user_id: int,
):

    # Check whether authenticated user exists
    owner = (
        db.query(models.user)
        .filter(models.user.id == user_id)
        .first()
    )

    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    # Create task object
    new_task = models.task(
        title=task_data.title,
        description=task_data.description,
        owner_id=user_id,
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    delete_cached_user(user_id)

    logger.info(
        "Task created | task_id=%s | user_id=%s",
        new_task.id,
        user_id,
    )

    return new_task


# GET ALL TASKS
def get_tasks(
    db: Session,
    user_id: int | None,
):

    query = db.query(models.task)
    if user_id is not None:
        query = query.filter(models.task.owner_id == user_id)

    return query.all()


# GET TASK BY ID WITH REDIS CACHING

def get_task(
    db: Session,
    task_id: int,
    user_id: int | None,
):  

    if user_id is not None:
        cached_task = get_cached_task(
            user_id=user_id,
            task_id=task_id,
        )

        if cached_task is not None:
            logger.info(
                "Returning task from Redis | task_id=%s",
                task_id
            )
            return cached_task

    query = db.query(models.task).filter(models.task.id == task_id)
    if user_id is not None:
        query = query.filter(models.task.owner_id == user_id)
    task = query.first()

    # STEP 4: Check task exists
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    if user_id is None:
        return task

    # STEP 5: Convert SQLAlchemy object to Pydantic
    task_response = schemas.taskresponse.model_validate(
        task,
        from_attributes=True,
    )

    # STEP 6: Convert to JSON-compatible dictionary
    task_data = task_response.model_dump(mode="json")

    # STEP 7: Store in Redis
    set_cached_task(
        user_id=user_id,
        task_id=task_id,
        task_data=task_data,
    )

    # STEP 8: Return response
    return task_response


# UPDATE TASK (PUT)
def update_task(
    db: Session,
    task_id: int,
    task_data: schemas.taskupdate,
    user_id: int,
):

    db_task = (
        db.query(models.task)
        .filter(
            models.task.id == task_id,
            models.task.owner_id == user_id,
        )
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

    # Invalidate Redis cache after successful update
    delete_cached_task(
        user_id=user_id,
        task_id=task_id,
    )
    delete_cached_user(user_id)

    logger.info(
        "Task updated and cache invalidated | task_id=%s",
        task_id,
    )

    return db_task


# DELETE TASK
def delete_task(
    db: Session,
    task_id: int,
    user_id: int,
):

    db_task = (
        db.query(models.task)
        .filter(
            models.task.id == task_id,
            models.task.owner_id == user_id,
        )
        .first()
    )

    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    db.delete(db_task)
    db.commit()

    # Delete task from Redis cache
    delete_cached_task(
        user_id=user_id,
        task_id=task_id,
    )
    delete_cached_user(user_id)

    logger.info(
        "Task deleted and cache invalidated | task_id=%s",
        task_id,
    )

    return {"message": "task deleted successfully"}


# PARTIAL UPDATE TASK (PATCH)
def patch_task(
    db: Session,
    task_id: int,
    task_data: schemas.taskupdate,
    user_id: int,
):

    task = (
        db.query(models.task)
        .filter(
            models.task.id == task_id,
            models.task.owner_id == user_id,
        )
        .first()
    )

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    # Get only fields explicitly sent by client
    update_data = task_data.model_dump(exclude_unset=True)

    # Update provided fields
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    # Invalidate Redis cache
    delete_cached_task(
        user_id=user_id,
        task_id=task_id,
    )
    delete_cached_user(user_id)

    logger.info(
        "Task patched and cache invalidated | task_id=%s",
        task_id,
    )

    return task


# ==========================================================
# USER SERVICES
# ==========================================================


# CREATE USER
def create_user(
    db: Session,
    user_data: schemas.usercreate,
):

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

    delete_cached_user(new_user.id)

    return new_user


# GET ALL USERS
def get_users(db: Session):
    cached_users = get_cached_users()
    if cached_users is not None:
        return cached_users

    users = db.query(models.user).all()
    user_responses = [
        schemas.userresponse.model_validate(user).model_dump(mode="json")
        for user in users
    ]
    set_cached_users(user_responses)
    return user_responses


# GET USER BY ID
def get_user(
    db: Session,
    user_id: int,
):
    cached_user = get_cached_user(user_id)
    if cached_user is not None:
        return cached_user

    user = (
        db.query(models.user)
        .filter(models.user.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    user_response = schemas.userresponse.model_validate(user)
    user_data = user_response.model_dump(mode="json")
    set_cached_user(user_id, user_data)
    return user_response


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
            detail="User Not Found",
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

    delete_cached_user(user_id)

    return db_user


# DELETE USER
def delete_user(
    db: Session,
    user_id: int,
):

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

    delete_cached_user(user_id)

    return {"message": "User deleted successfully"}


# ==========================================================
# LOGIN SERVICE
# ==========================================================


# LOGIN HELPER
def login_user(
    email: str,
    password: str,
    db: Session,
):

    user = (
        db.query(models.user)
        .filter(models.user.email == email)
        .first()
    )

    if user is None or not verify_password(
        password,
        user.password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Email or Password",
        )

    access_token = create_access_token(
        {"user_id": user.id}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }