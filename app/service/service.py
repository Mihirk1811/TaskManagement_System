import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from .. import schemas
from .. import models
from ..utils.password import hash_password, verify_password
from ..oauth2 import create_access_token

# Redis cache functions                                 

from ..cache.task_cache import (
    get_cached_task,
    get_cached_task_list,
    set_cached_task,
    set_cached_task_list,
    delete_cached_task,
    delete_cached_task_lists,
)
from ..cache.user_cache import (
    get_cached_users,
    set_cached_users,
    get_cached_user,
    set_cached_user,
    delete_cached_user,
    get_cached_admin_users,
    set_cached_admin_users,
)

logger = logging.getLogger(__name__)


def _validate_assignee(
    db: Session,
    owner_id: int,
    assignee_id: int | None,
) -> None:
    if assignee_id is None:
        return

    assignee = (
        db.query(models.User)
        .filter(models.User.id == assignee_id)
        .first()
    )
    if assignee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {assignee_id} not found",
        )


def _validate_task_update(update_data: dict) -> None:
    for field in ("title", "completed"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field} cannot be null",
            )


def _invalidate_task_caches(
    task_id: int,
    user_ids: set[int | None],
) -> None:
    for user_id in user_ids - {None}:
        delete_cached_task(user_id=user_id, task_id=task_id)
        delete_cached_user(user_id)
    delete_cached_task_lists()


# ==========================================================
# TASK SERVICES
# ==========================================================


# CREATE TASK
def create_task(
    db: Session,
    task_data: schemas.TaskCreate,
    user_id: int,
    is_admin: bool = False,
):

    # Check whether authenticated user exists
    owner = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if owner is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    if task_data.assignee_id is not None and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can assign tasks",
        )

    _validate_assignee(db, user_id, task_data.assignee_id)

    # Create task object
    new_task = models.Task(
        title=task_data.title,
        description=task_data.description,
        deadline=task_data.deadline,
        priority=task_data.priority,
        owner_id=user_id,
        assignee_id=task_data.assignee_id,
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    _invalidate_task_caches(
        task_id=new_task.id,
        user_ids={user_id, new_task.assignee_id},
    )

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
    page: int = 1,
    page_size: int = 20,
    scope: str = "all",
):
    cached_tasks = get_cached_task_list(
        user_id=user_id,
        scope=scope,
        page=page,
        page_size=page_size,
    )
    if cached_tasks is not None:
        return schemas.TaskPaginatedResponse.model_validate(cached_tasks)

    query = db.query(models.Task).options(
        joinedload(models.Task.owner),
        joinedload(models.Task.assignee),
    )
    if user_id is not None:
        query = query.filter(
            or_(
                models.Task.owner_id == user_id,
                models.Task.assignee_id == user_id,
            )
        )

    if scope == "assigned_to_me":
        query = query.filter(models.Task.assignee_id == user_id)
    elif scope == "assigned_by_me":
        query = query.filter(
            models.Task.owner_id == user_id,
            models.Task.assignee_id.is_not(None),
            models.Task.assignee_id != user_id,
        )
    elif scope == "dashboard_mine":
        query = query.filter(
            or_(
                models.Task.assignee_id == user_id,
                (
                    (models.Task.owner_id == user_id)
                    & models.Task.assignee_id.is_(None)
                ),
            )
        )
    elif scope == "dashboard_team":
        query = query.filter(
            models.Task.owner_id == user_id,
            models.Task.assignee_id.is_not(None),
            models.Task.assignee_id != user_id,
        )

    total = query.order_by(None).count()
    completed_count = query.filter(models.Task.completed.is_(True)).count()
    in_progress_count = total - completed_count
    items = (
        query.order_by(
            models.Task.created_at.desc(),
            models.Task.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    response = schemas.TaskPaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
        completed_count=completed_count,
        in_progress_count=in_progress_count,
    )
    set_cached_task_list(
        user_id=user_id,
        scope=scope,
        page=page,
        page_size=page_size,
        task_list_data=response.model_dump(mode="json"),
    )
    return response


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
                task_id,
            )
            return cached_task

    query = db.query(models.Task).filter(models.Task.id == task_id)
    if user_id is not None:
        query = query.filter(
            or_(
                models.Task.owner_id == user_id,
                models.Task.assignee_id == user_id,
            )
        )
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
    task_response = schemas.TaskResponse.model_validate(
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
    task_data: schemas.TaskUpdate,
    user_id: int,
    is_admin: bool = False,
):

    db_task = (
        db.query(models.Task)
        .filter(
            models.Task.id == task_id,
            models.Task.owner_id == user_id,
        )
        .first()
    )

    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task Not Found",
        )

    update_data = task_data.model_dump(exclude_unset=True)
    _validate_task_update(update_data)
    if "assignee_id" in update_data:
        if not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can assign tasks",
            )
        _validate_assignee(db, user_id, update_data["assignee_id"])

    previous_assignee_id = db_task.assignee_id
    for field, value in update_data.items():
        setattr(db_task, field, value)

    db.commit()
    db.refresh(db_task)

    _invalidate_task_caches(
        task_id=task_id,
        user_ids={
            user_id,
            previous_assignee_id,
            db_task.assignee_id,
        },
    )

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
        db.query(models.Task)
        .filter(
            models.Task.id == task_id,
            models.Task.owner_id == user_id,
        )
        .first()
    )

    if db_task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    user_ids = {db_task.owner_id, db_task.assignee_id}
    db.delete(db_task)
    db.commit()

    _invalidate_task_caches(task_id=task_id, user_ids=user_ids)

    logger.info(
        "Task deleted and cache invalidated | task_id=%s",
        task_id,
    )

    return {"message": "task deleted successfully"}


# PARTIAL UPDATE TASK (PATCH)
def patch_task(
    db: Session,
    task_id: int,
    task_data: schemas.TaskUpdate,
    user_id: int,
    is_admin: bool = False,
):

    task = (
        db.query(models.Task)
        .filter(
            models.Task.id == task_id,
            or_(
                models.Task.owner_id == user_id,
                models.Task.assignee_id == user_id,
            ),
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
    _validate_task_update(update_data)

    is_owner = task.owner_id == user_id
    if "assignee_id" in update_data and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can assign tasks",
        )
    if not is_owner and set(update_data) - {"completed"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assignees can only update task completion",
        )

    previous_assignee_id = task.assignee_id
    if is_admin and "assignee_id" in update_data:
        _validate_assignee(db, task.owner_id, update_data["assignee_id"])

    # Update provided fields
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    _invalidate_task_caches(
        task_id=task_id,
        user_ids={
            task.owner_id,
            previous_assignee_id,
            task.assignee_id,
        },
    )

    logger.info(
        "Task patched and cache invalidated | task_id=%s",
        task_id,
    )

    return task


def get_admin_users(
    db: Session,
    page: int = 1,
    page_size: int = 20,
):
    cached_users = get_cached_admin_users(page, page_size)
    if cached_users is not None:
        return schemas.UserPaginatedResponse.model_validate(cached_users)

    query = db.query(models.User)
    total = query.count()
    team_leader_count = query.filter(
        models.User.role == models.ROLE_TEAM_LEADER
    ).count()
    member_count = query.filter(
        models.User.role == models.ROLE_MEMBER
    ).count()
    items = (
        query.order_by(models.User.name, models.User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    response = schemas.UserPaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
        team_leader_count=team_leader_count,
        member_count=member_count,
    )
    set_cached_admin_users(
        page,
        page_size,
        response.model_dump(mode="json"),
    )
    return response


def get_admin_tasks(
    db: Session,
    owner_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
):
    cached_tasks = get_cached_task_list(
        user_id=None,
        scope="admin",
        page=page,
        page_size=page_size,
        owner_id=owner_id,
    )
    if cached_tasks is not None:
        return schemas.TaskPaginatedResponse.model_validate(cached_tasks)

    query = db.query(models.Task).options(
        joinedload(models.Task.owner),
        joinedload(models.Task.assignee),
    )
    if owner_id is not None:
        query = query.filter(models.Task.owner_id == owner_id)

    total = query.order_by(None).count()
    completed_count = query.filter(models.Task.completed.is_(True)).count()
    in_progress_count = total - completed_count
    items = (
        query.order_by(
            models.Task.created_at.desc(),
            models.Task.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    response = schemas.TaskPaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
        completed_count=completed_count,
        in_progress_count=in_progress_count,
    )
    set_cached_task_list(
        user_id=None,
        scope="admin",
        page=page,
        page_size=page_size,
        owner_id=owner_id,
        task_list_data=response.model_dump(mode="json"),
    )
    return response


def update_team_leader_role(
    db: Session,
    user_id: int,
    role: str,
):
    target_user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    if target_user.role == models.ROLE_SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The main administrator role cannot be changed",
        )

    target_user.role = role
    db.commit()
    db.refresh(target_user)
    delete_cached_user(target_user.id)
    return target_user


def assign_admin_task(
    db: Session,
    task_id: int,
    assignee_id: int | None,
    owner_id: int | None = None,
):
    query = db.query(models.Task).filter(models.Task.id == task_id)
    if owner_id is not None:
        query = query.filter(models.Task.owner_id == owner_id)
    task = query.first()
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    previous_assignee_id = task.assignee_id
    if previous_assignee_id != assignee_id:
        _validate_assignee(db, task.owner_id, assignee_id)
        task.assignee_id = assignee_id
        db.commit()
        db.refresh(task)
        _invalidate_task_caches(
            task_id=task.id,
            user_ids={
                task.owner_id,
                previous_assignee_id,
                task.assignee_id,
            },
        )

    return task, previous_assignee_id != task.assignee_id


def delete_admin_task(
    db: Session,
    task_id: int,
    owner_id: int | None = None,
):
    query = db.query(models.Task).filter(models.Task.id == task_id)
    if owner_id is not None:
        query = query.filter(models.Task.owner_id == owner_id)
    task = query.first()
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )

    user_ids = {task.owner_id, task.assignee_id}
    db.delete(task)
    db.commit()
    _invalidate_task_caches(task_id=task_id, user_ids=user_ids)
    return {"message": "Task deleted successfully"}


def create_admin_tasks_for_all(
    db: Session,
    task_data: schemas.AdminTaskCreateAll,
    owner_id: int,
):
    users = (
        db.query(models.User)
        .filter(models.User.id != owner_id)
        .order_by(models.User.name)
        .all()
    )
    if not users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="There are no other users to assign this task to",
        )

    tasks = [
        models.Task(
            title=task_data.title,
            description=task_data.description,
            deadline=task_data.deadline,
            priority=task_data.priority,
            owner_id=owner_id,
            assignee_id=assignee.id,
        )
        for assignee in users
    ]
    db.add_all(tasks)
    db.commit()
    for task in tasks:
        db.refresh(task)
        _invalidate_task_caches(
            task_id=task.id,
            user_ids={owner_id, task.assignee_id},
        )
    return tasks


# ==========================================================
# USER SERVICES
# ==========================================================


# CREATE USER
def create_user(
    db: Session,
    user_data: schemas.UserCreate,
):
    email = str(user_data.email).strip().lower()

    existing_user = (
        db.query(models.User)
        .filter(func.lower(models.User.email) == email)
        .first()
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    new_user = models.User(
        name=user_data.name,
        email=email,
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

    users = db.query(models.User).all()
    user_responses = [
        schemas.UserResponse.model_validate(user).model_dump(mode="json")
        for user in users
    ]
    set_cached_users(user_responses)
    return user_responses


def get_assignable_users(
    db: Session,
    current_user_id: int,
    page: int = 1,
    page_size: int = 20,
):
    query = db.query(models.User).filter(
        models.User.id != current_user_id
    )
    total = query.count()
    users = (
        query.order_by(models.User.name, models.User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return schemas.PaginatedResponse[schemas.UserOption](
        items=users,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


# GET USER BY ID
def get_user(
    db: Session,
    user_id: int,
):
    cached_user = get_cached_user(user_id)
    if cached_user is not None:
        return cached_user

    user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )

    user_response = schemas.UserResponse.model_validate(user)
    user_data = user_response.model_dump(mode="json")
    set_cached_user(user_id, user_data)
    return user_response


# UPDATE USER
def update_user(
    db: Session,
    user_id: int,
    user_data: schemas.UserUpdate,
):
    email = str(user_data.email).strip().lower()

    db_user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if db_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User Not Found",
        )

    existing_user = (
        db.query(models.User)
        .filter(
            func.lower(models.User.email) == email,
            models.User.id != user_id,
        )
        .first()
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    db_user.name = user_data.name
    db_user.email = email
    db_user.password = hash_password(user_data.password)

    db.commit()
    db.refresh(db_user)

    delete_cached_user(user_id)

    return db_user


def update_profile(
    db: Session,
    user_id: int,
    profile_data: schemas.ProfileUpdate,
):
    email = str(profile_data.email).strip().lower()
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    existing_user = (
        db.query(models.User)
        .filter(
            func.lower(models.User.email) == email,
            models.User.id != user_id,
        )
        .first()
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    if user.email is None or user.email.lower() != email:
        user.password_reset_token_hash = None
        user.password_reset_expires_at = None
    user.name = profile_data.name
    user.email = email
    user.bio = profile_data.bio
    db.commit()
    db.refresh(user)
    delete_cached_user(user_id)
    return user


def change_password(
    db: Session,
    user_id: int,
    password_data: schemas.PasswordChange,
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    if not verify_password(password_data.current_password, user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    user.password = hash_password(password_data.new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    db.commit()
    delete_cached_user(user_id)
    return {"message": "Password changed successfully"}


def create_password_reset(
    db: Session,
    email: str,
) -> tuple[str, str, str] | None:
    user = (
        db.query(models.User)
        .filter(func.lower(models.User.email) == email.strip().lower())
        .first()
    )
    if user is None or user.email is None:
        return None

    token = secrets.token_urlsafe(32)
    user.password_reset_token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()
    user.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=30
    )
    db.commit()
    return user.email, user.name, token


def complete_password_reset(
    db: Session,
    token: str,
    new_password: str,
):
    invalid_link = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Password reset link is invalid or has expired",
    )
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    user = (
        db.query(models.User)
        .filter(models.User.password_reset_token_hash == token_hash)
        .first()
    )
    if user is None or user.password_reset_expires_at is None:
        raise invalid_link

    expires_at = user.password_reset_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        user.password_reset_token_hash = None
        user.password_reset_expires_at = None
        db.commit()
        raise invalid_link

    user.password = hash_password(new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    db.commit()
    delete_cached_user(user.id)
    return {"message": "Password reset successfully"}


# DELETE USER
def delete_user(
    db: Session,
    user_id: int,
    acting_admin_id: int,
):

    user = (
        db.query(models.User)
        .filter(models.User.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if user.role == models.ROLE_SUPER_ADMIN or user.id == acting_admin_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The main administrator account cannot be removed",
        )

    acting_admin = (
        db.query(models.User)
        .filter(models.User.id == acting_admin_id)
        .first()
    )
    if acting_admin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Main administrator not found",
        )

    related_tasks = (
        db.query(models.Task)
        .filter(
            or_(
                models.Task.owner_id == user_id,
                models.Task.assignee_id == user_id,
            )
        )
        .all()
    )

    for task in related_tasks:
        if task.owner_id == user_id:
            task.owner = acting_admin
        if task.assignee_id == user_id:
            task.assignee = None

    db.delete(user)
    db.commit()

    for task in related_tasks:
        _invalidate_task_caches(
            task_id=task.id,
            user_ids={
                user_id,
                acting_admin_id,
                task.owner_id,
                task.assignee_id,
            },
        )
    delete_cached_user(user_id)

    return {
        "message": "User deleted successfully",
        "tasks_preserved": len(related_tasks),
    }


# ==========================================================
# LOGIN SERVICE
# ==========================================================


# LOGIN HELPER
def login_user(
    email: str,
    password: str,
    db: Session,
):
    email = email.strip().lower()

    user = (
        db.query(models.User)
        .filter(func.lower(models.User.email) == email)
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