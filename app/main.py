import logging

from fastapi import FastAPI, HTTPException, status
from sqlalchemy import literal, select
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.database import DbSession
from app.log_config import setup_logging
from app.routers import comments, labels, projects, tasks, users

logger = logging.getLogger("taskflow")
setup_logging(settings.log_level)

app = FastAPI(title="TaskFlow API", version="1.0.0")
app.include_router(users.router, prefix="/v1/users", tags=["users"])
app.include_router(projects.router, prefix="/v1/projects", tags=["projects"])
app.include_router(labels.router, prefix="/v1/labels", tags=["labels"])
app.include_router(tasks.router, prefix="/v1/tasks", tags=["tasks"])
app.include_router(comments.router, prefix="/v1/comments", tags=["comments"])


@app.get("/health")
def health(db: DbSession) -> dict[str, str]:
    try:
        db.scalar(select(literal(1)))
    except SQLAlchemyError as exc:
        logger.critical("database is unreachable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc
    logger.info("health check passed")
    return {"status": "ok", "database": "up"}
