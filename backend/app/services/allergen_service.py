from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.allergen import Allergen
from app.schemas.allergen import AllergenCreate, AllergenUpdate


def create_allergen(db: Session, allergen_data: AllergenCreate):
    existing_allergen = db.scalar(
        select(Allergen).where(
            Allergen.name == allergen_data.name
        )
    )

    if existing_allergen:
        raise ValueError("Allergen already exists")

    allergen = Allergen(
        **allergen_data.model_dump()
    )

    db.add(allergen)
    db.commit()
    db.refresh(allergen)

    return allergen


def get_allergen(db: Session, allergen_id: int):
    return db.get(Allergen, allergen_id)


def get_allergens(db: Session):
    statement = select(Allergen).order_by(Allergen.id)

    return db.scalars(statement).all()


def update_allergen(
    db: Session,
    allergen_id: int,
    allergen_data: AllergenUpdate
):
    allergen = db.get(Allergen, allergen_id)

    if not allergen:
        return None

    update_data = allergen_data.model_dump(
        exclude_unset=True
    )

    if "name" in update_data:
        existing_allergen = db.scalar(
            select(Allergen).where(
                Allergen.name == update_data["name"],
                Allergen.id != allergen_id
            )
        )

        if existing_allergen:
            raise ValueError("Allergen name already exists")

    for key, value in update_data.items():
        setattr(allergen, key, value)

    db.commit()
    db.refresh(allergen)

    return allergen


def delete_allergen(db: Session, allergen_id: int):
    allergen = db.get(Allergen, allergen_id)

    if not allergen:
        return False

    db.delete(allergen)
    db.commit()

    return True
