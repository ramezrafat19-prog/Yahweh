
from app.core.database import SessionLocal
from app.models import Category, MenuItem, Ingredient, Allergen

db = SessionLocal()

try:
    # 1. Create Category
    category = Category(
        name="Burgers",
        description="Burger meals"
    )

    # 2. Create Ingredients
    chicken = Ingredient(name="Chicken")
    cheese = Ingredient(name="Cheese")

    # 3. Create Allergens
    milk = Allergen(name="Milk")
    wheat = Allergen(name="Wheat")

    # 4. Create Menu Item
    burger = MenuItem(
        name="Chicken Burger",
        price=150.00,
        category=category,
        ingredients=[chicken, cheese],
        allergens=[milk, wheat]
    )

    db.add(burger)
    db.commit()
    db.refresh(burger)

    # 5. Read Relationships
    print("\nMenu Item:", burger.name)

    print("\nIngredients:")
    for ingredient in burger.ingredients:
        print("-", ingredient.name)

    print("\nAllergens:")
    for allergen in burger.allergens:
        print("-", allergen.name)

except Exception as e:
    db.rollback()
    print("Error:", e)

finally:
    db.close()
