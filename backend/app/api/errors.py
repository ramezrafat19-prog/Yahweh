from typing import NoReturn

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.exceptions import (
    DuplicateRecordError,
    InvalidOrderError,
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)


def raise_service_error(
    error: (
        DuplicateRecordError
        | InvalidOrderError
        | RecordHasDependenciesError
        | RelatedRecordNotFoundError
    )
) -> NoReturn:
    if isinstance(error, (InvalidOrderError, RelatedRecordNotFoundError)):
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error)
    )


def raise_database_error(db: Session) -> NoReturn:
    db.rollback()
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Database error occurred"
    )


def raise_integrity_error(db: Session) -> NoReturn:
    db.rollback()
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Record conflicts with an existing database constraint"
    )
