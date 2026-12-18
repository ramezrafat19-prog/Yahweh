from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reservation import Reservation
from app.models.restaurant_table import RestaurantTable
from app.models.user import User
from app.schemas.reservation import ReservationCreate, ReservationUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    OwnershipViolationError,
    RelatedRecordNotFoundError,
)


def _validate_references(
    db: Session,
    user_id: int,
    table_id: int,
    owner_id: int,
):
    if db.get(User, user_id) is None:
        raise RelatedRecordNotFoundError("User not found")
    if user_id != owner_id:
        raise OwnershipViolationError
    if db.get(RestaurantTable, table_id) is None:
        raise RelatedRecordNotFoundError("Restaurant table not found")


def create_reservation(
    db: Session,
    reservation_data: ReservationCreate,
    owner_id: int,
):
    _validate_references(
        db,
        reservation_data.user_id,
        reservation_data.table_id,
        owner_id,
    )
    reservation = Reservation(**reservation_data.model_dump())
    db.add(reservation)
    return commit_and_refresh(db, reservation)


def get_reservation(db: Session, reservation_id: int, owner_id: int):
    return db.scalar(
        select(Reservation).where(
            Reservation.id == reservation_id,
            Reservation.user_id == owner_id,
        )
    )


def get_reservations(db: Session, owner_id: int):
    return db.scalars(
        select(Reservation)
        .where(Reservation.user_id == owner_id)
        .order_by(Reservation.id)
    ).all()


def update_reservation(
    db: Session,
    reservation_id: int,
    owner_id: int,
    reservation_data: ReservationUpdate,
):
    reservation = get_reservation(db, reservation_id, owner_id)
    if reservation is None:
        return None

    update_data = reservation_data.model_dump(exclude_unset=True)
    user_id = update_data.get("user_id", reservation.user_id)
    table_id = update_data.get("table_id", reservation.table_id)
    _validate_references(db, user_id, table_id, owner_id)

    for key, value in update_data.items():
        setattr(reservation, key, value)
    return commit_and_refresh(db, reservation)


def delete_reservation(db: Session, reservation_id: int, owner_id: int):
    reservation = get_reservation(db, reservation_id, owner_id)
    if reservation is None:
        return False

    db.delete(reservation)
    commit(db)
    return True
