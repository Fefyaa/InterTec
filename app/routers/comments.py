from fastapi import APIRouter, Response, status
from sqlalchemy import select

from app import models, schemas
from app.database import DbSession
from app.routers.common import commit_or_409, get_or_404

router = APIRouter()


@router.get("", response_model=list[schemas.CommentRead])
def list_comments(
    db: DbSession,
    task_id: int | None = None,
) -> list[models.Comment]:
    statement = select(models.Comment)
    if task_id is not None:
        statement = statement.where(models.Comment.task_id == task_id)
    statement = statement.order_by(models.Comment.id)
    return list(db.scalars(statement).all())


@router.get("/{comment_id}", response_model=schemas.CommentRead)
def get_comment(comment_id: int, db: DbSession) -> models.Comment:
    return get_or_404(db, models.Comment, comment_id, "Comment")


@router.post(
    "",
    response_model=schemas.CommentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    payload: schemas.CommentCreate,
    db: DbSession,
) -> models.Comment:
    comment = models.Comment(**payload.model_dump())
    db.add(comment)
    commit_or_409(db)
    db.refresh(comment)
    return comment


@router.patch("/{comment_id}", response_model=schemas.CommentRead)
def update_comment(
    comment_id: int,
    payload: schemas.CommentUpdate,
    db: DbSession,
) -> models.Comment:
    comment = get_or_404(db, models.Comment, comment_id, "Comment")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(comment, field, value)
    commit_or_409(db)
    db.refresh(comment)
    return comment


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(comment_id: int, db: DbSession) -> Response:
    comment = get_or_404(db, models.Comment, comment_id, "Comment")
    db.delete(comment)
    commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
