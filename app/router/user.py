
from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import schemas, service
from ..database import get_db
from ..oauth2 import oauth2_scheme
from app.tasks.email_tasks import send_welcome_email


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


# CREATE USER
@router.post(
    "/",
    response_model=schemas.userresponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(oauth2_scheme)],
)
def create_user(
    user: schemas.usercreate,
    db: Session = Depends(get_db),
):
    new_user = service.create_user(db, user)
    send_welcome_email.delay(
    user_email=new_user.email,
    username=new_user.name
    )
    return new_user


# GET ALL USERS
@router.get(
    "/",
    response_model=list[schemas.userresponse],
    status_code=status.HTTP_200_OK,
)
def get_users(db: Session = Depends(get_db)):
    return service.get_users(db)


# GET USER BY ID
@router.get(
    "/{id}",
    response_model=schemas.userresponse,
    status_code=status.HTTP_200_OK,
)
def get_user(
    id: int,
    db: Session = Depends(get_db),
):
    return service.get_user(db, id)


# UPDATE USER
@router.put(
    "/{id}",
    response_model=schemas.userresponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(oauth2_scheme)],
)
def update_user(
    id: int,
    user: schemas.userupdate,
    db: Session = Depends(get_db),
):
    return service.update_user(db, id, user)


# DELETE USER
@router.delete("/{id}", dependencies=[Depends(oauth2_scheme)])
def delete_user(
    id: int,
    db: Session = Depends(get_db),
):
    return service.delete_user(db, id)


# LOGIN
@router.post("/token", response_model=schemas.token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return service.login_user(
        form_data.username,
        form_data.password,
        db,
    )
