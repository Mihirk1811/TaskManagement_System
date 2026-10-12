from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..utils.password import hash_password,verify_password
from ..oauth2 import create_access_token



router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.post('/', response_model=schemas.userresponse, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.usercreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.user).filter(models.user.email == user.email).first()
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    new_user = models.user(
        name=user.name,
        email=user.email,
        password=hash_password(user.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.get('/', response_model=list[schemas.userresponse], status_code=status.HTTP_200_OK)
def get_users(db: Session = Depends(get_db)):
    users = db.query(models.user).all()
    return users


@router.get('/{id}', response_model=schemas.userresponse, status_code=status.HTTP_200_OK)
def get_user(id: int, db: Session = Depends(get_db)):
    user = db.query(models.user).filter(models.user.id == id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"user with id {id} not found")
    return user


@router.put('/{id}', response_model=schemas.userresponse, status_code=status.HTTP_200_OK)
def update_user(id: int, user: schemas.userupdate, db: Session = Depends(get_db)):
    db_user = db.query(models.user).filter(models.user.id == id).first()

    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user Not Found")

    existing_user = (
        db.query(models.user)
        .filter(models.user.email == user.email, models.user.id != id)
        .first()
    )
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    db_user.name = user.name
    db_user.email = user.email
    db_user.password = hash_password(user.password)

    db.commit()
    db.refresh(db_user)

    return db_user


@router.delete('/{id}',status_code=status.HTTP_200_OK)
def delete_user(id: int, db: Session = Depends(get_db)) -> None:
    db_user = db.query(models.user).filter(models.user.id == id).first()

    if db_user is not None:
        db.delete(db_user)
        db.commit()

    return {"message":"user deleted succesfully"}


# ---------------------


def _login(email: str, password: str, db: Session):
    user = db.query(models.user).filter(models.user.email == email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Email Or Password",
        )

    if not verify_password(password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Email or Password",
        )

    access_token = create_access_token({"user_id": user.id})

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@router.post('/login/')
def login(login_data: schemas.login, db: Session = Depends(get_db)):
    return _login(login_data.email, login_data.password, db)


@router.post('/token')
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    return _login(form_data.username, form_data.password, db)