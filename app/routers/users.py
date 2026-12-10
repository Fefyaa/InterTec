from fastapi import APIRouter, Response, status
from sqlalchemy import select

from app import models, schemas
from app.database import DbSession
from app.routers.common import commit_or_409, get_or_404

router = APIRouter()


@router.get("", response_model=list[schemas.UserRead])
def list_users(db: DbSession) -> list[models.User]:
    return list(db.scalars(select(models.User).order_by(models.User.id)).all())


@router.get("/{user_id}", response_model=schemas.UserRead)
def get_user(user_id: int, db: DbSession) -> models.User:
    return get_or_404(db, models.User, user_id, "User")


@router.post(
    "",
    response_model=schemas.UserRead,
    status_code=status.HTTP_201_CREATED,
)
def create_user(payload: schemas.UserCreate, db: DbSession) -> models.User:
    user = models.User(**payload.model_dump())
    db.add(user)
    commit_or_409(db)
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=schemas.UserRead)
def update_user(
    user_id: int,
    payload: schemas.UserUpdate,
    db: DbSession,
) -> models.User:
    user = get_or_404(db, models.User, user_id, "User")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    commit_or_409(db)
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: DbSession) -> Response:
    user = get_or_404(db, models.User, user_id, "User")
    db.delete(user)
    commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
