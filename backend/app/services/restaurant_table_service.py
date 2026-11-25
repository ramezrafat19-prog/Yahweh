from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reservation import Reservation
from app.models.restaurant_table import RestaurantTable
from app.schemas.restaurant_table import RestaurantTableCreate, RestaurantTableUpdate
from app.services.database import commit, commit_and_refresh
from app.services.exceptions import (
    DuplicateRecordError,
    RecordHasDependenciesError,
)


def create_restaurant_table(db: Session, table_data: RestaurantTableCreate):
    existing_table = db.scalar(
        select(RestaurantTable).where(
            RestaurantTable.table_number == table_data.table_number
        )
    )
    if existing_table:
        raise DuplicateRecordError("Table number already exists")

    table = RestaurantTable(**table_data.model_dump())
    db.add(table)
    return commit_and_refresh(db, table)


def get_restaurant_table(db: Session, table_id: int):
    return db.get(RestaurantTable, table_id)


def get_restaurant_tables(db: Session):
    return db.scalars(
        select(RestaurantTable).order_by(RestaurantTable.id)
    ).all()


def update_restaurant_table(
    db: Session,
    table_id: int,
    table_data: RestaurantTableUpdate,
):
    table = db.get(RestaurantTable, table_id)
    if table is None:
        return None

    update_data = table_data.model_dump(exclude_unset=True)
    if "table_number" in update_data:
        existing_table = db.scalar(
            select(RestaurantTable).where(
                RestaurantTable.table_number == update_data["table_number"],
                RestaurantTable.id != table_id,
            )
        )
        if existing_table:
            raise DuplicateRecordError("Table number already exists")

    for key, value in update_data.items():
        setattr(table, key, value)
    return commit_and_refresh(db, table)


def delete_restaurant_table(db: Session, table_id: int):
    table = db.get(RestaurantTable, table_id)
    if table is None:
        return False

    has_reservations = db.scalar(
        select(Reservation.id).where(
            Reservation.table_id == table_id
        ).limit(1)
    )
    if has_reservations:
        raise RecordHasDependenciesError(
            "Table has reservations and cannot be deleted"
        )

    db.delete(table)
    commit(db)
    return True
