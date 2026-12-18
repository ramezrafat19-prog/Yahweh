from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import (
    raise_database_error,
    raise_integrity_error,
    raise_service_error,
)
from app.core.database import get_db
from app.core.security import get_current_admin_user
from app.schemas.chunk import ChunkCreate, ChunkResponse, ChunkUpdate
from app.services.chunk_service import (
    create_chunk,
    delete_chunk,
    get_chunk,
    get_chunks,
    update_chunk,
)
from app.services.exceptions import (
    DuplicateRecordError,
    RelatedRecordNotFoundError,
)


router = APIRouter(prefix="/chunks", tags=["Chunks"])


@router.post(
    "/",
    response_model=ChunkResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin_user)],
)
def create_chunk_endpoint(chunk_data: ChunkCreate, db: Session = Depends(get_db)):
    try:
        return create_chunk(db, chunk_data)
    except (DuplicateRecordError, RelatedRecordNotFoundError) as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[ChunkResponse])
def get_chunks_endpoint(db: Session = Depends(get_db)):
    try:
        return get_chunks(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{chunk_id}", response_model=ChunkResponse)
def get_chunk_endpoint(chunk_id: int, db: Session = Depends(get_db)):
    try:
        chunk = get_chunk(db, chunk_id)
        if chunk is None:
            raise HTTPException(status_code=404, detail="Chunk not found")
        return chunk
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch(
    "/{chunk_id}",
    response_model=ChunkResponse,
    dependencies=[Depends(get_current_admin_user)],
)
def update_chunk_endpoint(
    chunk_id: int,
    chunk_data: ChunkUpdate,
    db: Session = Depends(get_db),
):
    try:
        chunk = update_chunk(db, chunk_id, chunk_data)
        if chunk is None:
            raise HTTPException(status_code=404, detail="Chunk not found")
        return chunk
    except (DuplicateRecordError, RelatedRecordNotFoundError) as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete(
    "/{chunk_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin_user)],
)
def delete_chunk_endpoint(chunk_id: int, db: Session = Depends(get_db)):
    try:
        if not delete_chunk(db, chunk_id):
            raise HTTPException(status_code=404, detail="Chunk not found")
    except SQLAlchemyError:
        raise_database_error(db)
