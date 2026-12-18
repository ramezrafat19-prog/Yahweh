from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.errors import raise_database_error, raise_service_error
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.reservation import ReservationCreate, ReservationResponse, ReservationUpdate
from app.services.exceptions import RelatedRecordNotFoundError
from app.services.reservation_service import (
    create_reservation,
    delete_reservation,
    get_reservation,
    get_reservations,
    update_reservation,
)


router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post("/", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def create_reservation_endpoint(
    reservation_data: ReservationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_reservation(db, reservation_data, current_user.id)
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[ReservationResponse])
def get_reservations_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_reservations(db, current_user.id)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{reservation_id}", response_model=ReservationResponse)
def get_reservation_endpoint(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        reservation = get_reservation(db, reservation_id, current_user.id)
        if reservation is None:
            raise HTTPException(status_code=404, detail="Reservation not found")
        return reservation
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{reservation_id}", response_model=ReservationResponse)
def update_reservation_endpoint(
    reservation_id: int,
    reservation_data: ReservationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        reservation = update_reservation(
            db,
            reservation_id,
            current_user.id,
            reservation_data,
        )
        if reservation is None:
            raise HTTPException(status_code=404, detail="Reservation not found")
        return reservation
    except RelatedRecordNotFoundError as error:
        raise_service_error(error)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reservation_endpoint(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if not delete_reservation(db, reservation_id, current_user.id):
            raise HTTPException(status_code=404, detail="Reservation not found")
    except SQLAlchemyError:
        raise_database_error(db)
