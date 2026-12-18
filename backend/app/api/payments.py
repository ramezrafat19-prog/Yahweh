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
from app.schemas.payment import PaymentCreate, PaymentResponse, PaymentUpdate
from app.services.exceptions import (
    DuplicateRecordError,
    RelatedRecordNotFoundError,
)
from app.services.payment_service import (
    create_payment,
    delete_payment,
    get_payment,
    get_payments,
    update_payment,
)


router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment_endpoint(
    payment_data: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return create_payment(db, payment_data, current_user.id)
    except (DuplicateRecordError, RelatedRecordNotFoundError) as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/", response_model=list[PaymentResponse])
def get_payments_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return get_payments(db, current_user.id)
    except SQLAlchemyError:
        raise_database_error(db)


@router.get("/{payment_id}", response_model=PaymentResponse)
def get_payment_endpoint(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        payment = get_payment(db, payment_id, current_user.id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found")
        return payment
    except SQLAlchemyError:
        raise_database_error(db)


@router.patch("/{payment_id}", response_model=PaymentResponse)
def update_payment_endpoint(
    payment_id: int,
    payment_data: PaymentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        payment = update_payment(
            db,
            payment_id,
            current_user.id,
            payment_data,
        )
        if payment is None:
            raise HTTPException(status_code=404, detail="Payment not found")
        return payment
    except (DuplicateRecordError, RelatedRecordNotFoundError) as error:
        raise_service_error(error)
    except IntegrityError:
        raise_integrity_error(db)
    except SQLAlchemyError:
        raise_database_error(db)


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment_endpoint(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if not delete_payment(db, payment_id, current_user.id):
            raise HTTPException(status_code=404, detail="Payment not found")
    except SQLAlchemyError:
        raise_database_error(db)
