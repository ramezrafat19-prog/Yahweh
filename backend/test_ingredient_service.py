from app.core.database import SessionLocal
from app.schemas.ingredient import IngredientCreate, IngredientUpdate
from app.services.ingredient_service import (
    create_ingredient,
    get_ingredient,
    get_ingredients,
    update_ingredient,
    delete_ingredient,
)


db = SessionLocal()

try:
    # 1. Create
    ingredient = create_ingredient(
        db,
        IngredientCreate(
            name="Test Tomato",
            description="Testing ingredient service"
        )
    )
    print("PASS: Ingredient created")

    ingredient_id = ingredient.id

    # 2. Get by ID
    result = get_ingredient(db, ingredient_id)
    assert result is not None
    assert result.name == "Test Tomato"
    print("PASS: Ingredient retrieved")

    # 3. Get all
    ingredients = get_ingredients(db)
    assert any(item.id == ingredient_id for item in ingredients)
    print("PASS: Ingredients retrieved")

    # 4. Update
    updated = update_ingredient(
        db,
        ingredient_id,
        IngredientUpdate(
            name="Updated Test Tomato",
            description="Updated description"
        )
    )
    assert updated.name == "Updated Test Tomato"
    print("PASS: Ingredient updated")

    # 5. Delete
    deleted = delete_ingredient(db, ingredient_id)
    assert deleted is True
    print("PASS: Ingredient deleted")

    # 6. Verify deletion
    result = get_ingredient(db, ingredient_id)
    assert result is None
    print("PASS: Missing ingredient handled")

    print("\nALL INGREDIENT CRUD TESTS PASSED!")

finally:
    db.close()