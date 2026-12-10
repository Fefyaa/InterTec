import logging

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

logger = logging.getLogger("taskflow")


def get_or_404[ModelT](
    db: Session,
    model: type[ModelT],
    object_id: int,
    name: str,
) -> ModelT:
    obj = db.get(model, object_id)
    if obj is None:
        logger.warning("%s not found: id=%s", name, object_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{name} not found",
        )
    return obj


def commit_or_409(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        logger.error("integrity conflict")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate value or invalid reference",
        ) from exc
    logger.info("transaction committed")
