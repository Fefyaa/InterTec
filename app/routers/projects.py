from fastapi import APIRouter, Response, status
from sqlalchemy import select

from app import models, schemas
from app.database import DbSession
from app.routers.common import commit_or_409, get_or_404

router = APIRouter()


@router.get("", response_model=list[schemas.ProjectRead])
def list_projects(db: DbSession) -> list[models.Project]:
    return list(db.scalars(select(models.Project).order_by(models.Project.id)).all())


@router.get("/{project_id}", response_model=schemas.ProjectRead)
def get_project(project_id: int, db: DbSession) -> models.Project:
    return get_or_404(db, models.Project, project_id, "Project")


@router.post(
    "",
    response_model=schemas.ProjectRead,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    payload: schemas.ProjectCreate,
    db: DbSession,
) -> models.Project:
    project = models.Project(**payload.model_dump())
    db.add(project)
    commit_or_409(db)
    db.refresh(project)
    return project


@router.patch("/{project_id}", response_model=schemas.ProjectRead)
def update_project(
    project_id: int,
    payload: schemas.ProjectUpdate,
    db: DbSession,
) -> models.Project:
    project = get_or_404(db, models.Project, project_id, "Project")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    commit_or_409(db)
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: DbSession) -> Response:
    project = get_or_404(db, models.Project, project_id, "Project")
    db.delete(project)
    commit_or_409(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
