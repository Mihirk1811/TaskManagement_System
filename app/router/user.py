
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..service import service
from .. import models
from .. import schemas
from ..database import get_db
from ..oauth2 import (
    get_current_admin,
    get_current_super_admin,
    get_current_user,
)
from app.config import settings
from app.tasks.email_tasks import (
    queue_password_reset_email,
    queue_welcome_email,
)


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


# CREATE USER
@router.post(
    "/",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_user)],
)
@router.post(
    "/register",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user: schemas.UserCreate,
    db: Session = Depends(get_db),
):
    new_user = service.create_user(db, user)
    queue_welcome_email(
        user_email=new_user.email,
        username=new_user.name,
    )
    return new_user


# GET ALL USERS
@router.get(
    "/",
    response_model=schemas.UserPaginatedResponse,
    status_code=status.HTTP_200_OK,
)
def get_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return service.get_admin_users(db, page=page, page_size=page_size)


# GET CURRENT USER
@router.get(
    "/me",
    response_model=schemas.CurrentUserResponse,
)
def get_current_user_details(
    current_user: models.User = Depends(get_current_user),
):
    return current_user


@router.patch(
    "/me",
    response_model=schemas.CurrentUserResponse,
)
def update_current_user_profile(
    profile: schemas.ProfileUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.update_profile(db, current_user.id, profile)


@router.post("/me/password")
def update_current_user_password(
    password_data: schemas.PasswordChange,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return service.change_password(db, current_user.id, password_data)


# GET ASSIGNEES
@router.get(
    "/assignees",
    response_model=schemas.PaginatedResponse[schemas.UserOption],
)
def get_assignable_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return service.get_assignable_users(
        db,
        current_user.id,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    request_data: schemas.ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    reset_request = service.create_password_reset(
        db,
        str(request_data.email),
    )
    if reset_request is not None:
        recipient_email, username, token = reset_request
        reset_url = (
            f"{settings.FRONTEND_URL.rstrip('/')}"
            f"/reset-password?token={token}"
        )
        queue_password_reset_email(
            recipient_email=recipient_email,
            username=username,
            reset_url=reset_url,
        )

    return {
        "message": "If an account exists for that email, a reset link has been sent."
    }


@router.post("/reset-password")
def reset_password(
    request_data: schemas.ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    return service.complete_password_reset(
        db,
        request_data.token,
        request_data.new_password,
    )


# GET USER BY ID
@router.get(
    "/{id}",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_200_OK,
)
def get_user(
    id: int,
    _: models.User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return service.get_user(db, id)


# UPDATE USER
@router.put(
    "/{id}",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def update_user(
    id: int,
    user: schemas.UserUpdate,
    db: Session = Depends(get_db),
):
    return service.update_user(db, id, user)


# DELETE USER
@router.delete("/{id}")
def delete_user(
    id: int,
    current_admin: models.User = Depends(get_current_super_admin),
    db: Session = Depends(get_db),
):
    return service.delete_user(db, id, acting_admin_id=current_admin.id)


# LOGIN
@router.post("/token", response_model=schemas.Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return service.login_user(
        form_data.username,
        form_data.password,
        db,
    )
