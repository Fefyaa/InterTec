from fastapi import APIRouter, Response, status
from sqlalchemy import select

from app import models, schemas
from app.database import DbSession
from app.routers.common import commit_or_409, get_or_404

router = APIRouter()


@router.get("", response_model=list[schemas.LabelRead])
def list_labels(db: DbSession) -> list[models.Label]:
    return list(db.scalars(select(models.Label).order_by(models.Label.id)).all())


@router.get("/{label_id}", response_model=schemas.LabelRead)
def get_label(label_id: int, db: DbSession) -> models.Label:
    return get_or_404(db, models.Label, label_id, "Label")


@router.post(
    "",
    response_model=schemas.LabelRead,
    status_code=status.HTTP_201_CREATED,
)
def create_label(payload: schemas.LabelCreate, db: DbSession) -> models.Label:
    label = models.Label(**payload.model_dump())
    db.add(label)
    commit_or_409(db)
    db.refresh(label)
    return label


@router.patch("/{label_id}", response_model=schemas.LabelRead)
def update_label(
    label_id: int,
    payload: schemas.LabelUpdate,
    db: DbSession,
) -> models.Label:
    label = get_or_404(db, models.Label, label_id, "Label")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(label, field, value)
    commit_or_409(db)
    db.refresh(label)
    return label


@router.delete("/{label_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_label(label_id: int, db: DbSession) -> Response:
    label = get_or_404(db, models.Label, label_id, "Label")
    db.delete(label)
    commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
