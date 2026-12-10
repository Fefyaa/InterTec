from fastapi import APIRouter, Response, status
from sqlalchemy import select

from app import models, schemas
from app.database import DbSession
from app.routers.common import commit_or_409, get_or_404

router = APIRouter()


@router.get("", response_model=list[schemas.TaskRead])
def list_tasks(
    db: DbSession,
    project_id: int | None = None,
    status: schemas.TaskStatus | None = None,
) -> list[models.Task]:
    statement = select(models.Task)
    if project_id is not None:
        statement = statement.where(models.Task.project_id == project_id)
    if status is not None:
        statement = statement.where(models.Task.status == status)
    statement = statement.order_by(models.Task.id)
    return list(db.scalars(statement).all())


@router.get("/{task_id}", response_model=schemas.TaskRead)
def get_task(task_id: int, db: DbSession) -> models.Task:
    return get_or_404(db, models.Task, task_id, "Task")


@router.post(
    "",
    response_model=schemas.TaskRead,
    status_code=status.HTTP_201_CREATED,
)
def create_task(payload: schemas.TaskCreate, db: DbSession) -> models.Task:
    task = models.Task(**payload.model_dump())
    db.add(task)
    commit_or_409(db)
    db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=schemas.TaskRead)
def update_task(
    task_id: int,
    payload: schemas.TaskUpdate,
    db: DbSession,
) -> models.Task:
    task = get_or_404(db, models.Task, task_id, "Task")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    commit_or_409(db)
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: DbSession) -> Response:
    task = get_or_404(db, models.Task, task_id, "Task")
    db.delete(task)
    commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
