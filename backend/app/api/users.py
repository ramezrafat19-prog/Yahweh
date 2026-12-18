from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import (
    raise_database_error,
    raise_integrity_error,
    raise_service_error,
)
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.user import (
    UserCreate,
    UserMeResponse,
    UserResponse,
    UserUpdate,
)
from app.services.exceptions import (
    DuplicateRecordError,
    RecordHasDependenciesError,
)
from app.services.user_service import (
    create_user,
    delete_user,
    get_user,
    get_users,
    update_user,
)


router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user_endpoint(user_data: UserCreate, db: Session = Depends(get_db)):
    try:
        return create_user(db, user_data)
    except DuplicateRecordError as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[UserResponse])
def get_users_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_users(db, current_user.id)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/me", response_model=UserMeResponse)
def get_current_user_endpoint(
    current_user: User = Depends(get_current_user),
):
    return current_user


@router.get("/{user_id}", response_model=UserResponse)
def get_user_endpoint(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        user = get_user(db, user_id, current_user.id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user_endpoint(
    user_id: int,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        user = update_user(db, user_id, current_user.id, user_data)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except DuplicateRecordError as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_endpoint(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if not delete_user(db, user_id, current_user.id):
            raise HTTPException(status_code=404, detail="User not found")
    except RecordHasDependenciesError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)
