from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.address import Address
from app.models.order import Order
from app.models.user import User
from app.schemas.address import AddressCreate, AddressUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RecordHasDependenciesError,
    RelatedRecordNotFoundError,
)


def create_address(db: Session, address_data: AddressCreate, owner_id: int):
    if db.get(User, address_data.user_id) is None:
        raise RelatedRecordNotFoundError("User not found")
    if address_data.user_id != owner_id:
        raise OwnershipViolationError

    address = Address(**address_data.model_dump())
    db.add(address)
    return commit_and_refresh(db, address)


def get_address(db: Session, address_id: int, owner_id: int):
    return db.scalar(
        select(Address).where(
            Address.id == address_id,
            Address.user_id == owner_id,
        )
    )


def get_addresses(db: Session, owner_id: int):
    return db.scalars(
        select(Address)
        .where(Address.user_id == owner_id)
        .order_by(Address.id)
    ).all()


def update_address(
    db: Session,
    address_id: int,
    owner_id: int,
    address_data: AddressUpdate,
):
    address = get_address(db, address_id, owner_id)
    if address is None:
        return None

    for key, value in address_data.model_dump(exclude_unset=True).items():
        setattr(address, key, value)
    return commit_and_refresh(db, address)


def delete_address(db: Session, address_id: int, owner_id: int):
    address = get_address(db, address_id, owner_id)
    if address is None:
        return False

    has_orders = db.scalar(
        select(Order.id).where(Order.address_id == address_id).limit(1)
    )
    if has_orders:
        raise RecordHasDependenciesError(
            "Address is referenced by an order and cannot be deleted"
        )

    db.delete(address)
    commit(db)
    return True
