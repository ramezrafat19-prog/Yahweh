
from pydantic import ValidationError
from app.schemas.category import CategoryCreate, CategoryUpdate


invalid_cases = [
    {"name": ""},
    {"name": "   "},
    {"name": "A" * 101},
    {"name": "Pizza", "image_url": "not-a-url"},
]

for index, data in enumerate(invalid_cases, start=1):
    try:
        CategoryCreate(**data)
        print(f"FAIL: Test {index} accepted invalid data")
    except ValidationError:
        print(f"PASS: Test {index} rejected invalid data")


# Test partial update
update = CategoryUpdate(is_active=False)

assert update.name is None
assert update.is_active is False

print("PASS: Partial update works")

print("\nALL CATEGORY VALIDATION TESTS COMPLETED!")
