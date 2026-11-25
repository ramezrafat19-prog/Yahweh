from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingredient import Ingredient
from app.schemas.ingredient import IngredientCreate, IngredientUpdate


def create_ingredient(
    db: Session,
    ingredient_data: IngredientCreate
):
    existing_ingredient = db.scalar(
        select(Ingredient).where(
            Ingredient.name == ingredient_data.name
        )
    )

    if existing_ingredient:
        raise ValueError("Ingredient already exists")

    ingredient = Ingredient(
        **ingredient_data.model_dump()
    )

    db.add(ingredient)
    db.commit()
    db.refresh(ingredient)

    return ingredient


def get_ingredient(db: Session, ingredient_id: int):
    return db.get(Ingredient, ingredient_id)


def get_ingredients(db: Session):
    statement = select(Ingredient).order_by(Ingredient.id)

    return db.scalars(statement).all()


def update_ingredient(
    db: Session,
    ingredient_id: int,
    ingredient_data: IngredientUpdate
):
    ingredient = db.get(Ingredient, ingredient_id)

    if not ingredient:
        return None

    update_data = ingredient_data.model_dump(
        exclude_unset=True
    )

    if "name" in update_data:
        existing_ingredient = db.scalar(
            select(Ingredient).where(
                Ingredient.name == update_data["name"],
                Ingredient.id != ingredient_id
            )
        )

        if existing_ingredient:
            raise ValueError("Ingredient name already exists")

    for key, value in update_data.items():
        setattr(ingredient, key, value)

    db.commit()
    db.refresh(ingredient)

    return ingredient


def delete_ingredient(db: Session, ingredient_id: int):
    ingredient = db.get(Ingredient, ingredient_id)

    if not ingredient:
        return False

    db.delete(ingredient)
    db.commit()

    return True