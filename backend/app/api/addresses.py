from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.address import AddressCreate, AddressResponse, AddressUpdate
from app.services.address_service import (
    create_address,
    delete_address,
    get_address,
    get_addresses,
    update_address,
)
from app.services.exceptions import (
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)


router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post("/", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
def create_address_endpoint(
    address_data: AddressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_address(db, address_data, current_user.id)
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[AddressResponse])
def get_addresses_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_addresses(db, current_user.id)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{address_id}", response_model=AddressResponse)
def get_address_endpoint(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        address = get_address(db, address_id, current_user.id)
        if address is None:
            raise HTTPException(status_code=404, detail="Address not found")
        return address
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{address_id}", response_model=AddressResponse)
def update_address_endpoint(
    address_id: int,
    address_data: AddressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        address = update_address(
            db,
            address_id,
            current_user.id,
            address_data,
        )
        if address is None:
            raise HTTPException(status_code=404, detail="Address not found")
        return address
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address_endpoint(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if not delete_address(db, address_id, current_user.id):
            raise HTTPException(status_code=404, detail="Address not found")
    except RecordHasDependenciesError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)
