
from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.services.category_service import (
    create_category,
    get_category,
    get_categories,
    update_category,
    delete_category,
)


db = SessionLocal()

try:
    # 1. CREATE
    category = create_category(
        db,
        CategoryCreate(
            name="Test Category",
            description="Temporary category"
        )
    )

    category_id = category.id

    assert category.name == "Test Category"
    print("PASS: Category created")

    # 2. READ ONE
    fetched_category = get_category(db, category_id)

    assert fetched_category is not None
    assert fetched_category.id == category_id
    print("PASS: Category retrieved")

    # 3. READ ALL
    categories = get_categories(db)

    assert any(item.id == category_id for item in categories)
    print("PASS: Categories retrieved")

    # 4. UPDATE
    updated_category = update_category(
        db,
        category_id,
        CategoryUpdate(
            description="Updated description",
            is_active=False
        )
    )

    assert updated_category.description == "Updated description"
    assert updated_category.is_active is False
    print("PASS: Category updated")

    # 5. DELETE
    deleted = delete_category(db, category_id)

    assert deleted is True
    assert get_category(db, category_id) is None
    print("PASS: Category deleted")

    # 6. NON-EXISTENT CATEGORY
    assert get_category(db, -1) is None
    assert delete_category(db, -1) is False
    print("PASS: Missing category handled")

    print("\nALL CATEGORY CRUD TESTS PASSED!")

finally:
    db.close()
