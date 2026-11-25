
from uuid import uuid4
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.core.database import SessionLocal
from app.models import User, Order, Document, Chunk


def run_test(db, test_name, operation):
    try:
        with db.begin_nested():
            operation()
            db.flush()

    except IntegrityError:
        print(f"PASS: {test_name} - Invalid data rejected")

    else:
        raise AssertionError(
            f"FAIL: {test_name} - Invalid data was accepted"
        )


db = SessionLocal()

try:
    # Create valid temporary test records
    unique_email = f"test_{uuid4().hex}@example.com"

    user = User(
        full_name="Integrity Test User",
        email=unique_email,
        password_hash="test_hash",
        role="customer",
        is_active=True
    )

    document = Document(
        title="Integrity Test Document",
        source="test.txt",
        source_type="text",
        content="This is a test document."
    )

    db.add_all([user, document])
    db.flush()

    print("Temporary test records created successfully.")

    # Test 1: Duplicate email
    def duplicate_email():
        db.add(
            User(
                full_name="Duplicate User",
                email=unique_email,
                password_hash="test_hash",
                role="customer",
                is_active=True
            )
        )

    run_test(db, "Duplicate Email", duplicate_email)

    # Test 2: Invalid foreign key
    def invalid_order_user():
        db.add(
            Order(
                user_id=-999999999,
                status="pending",
                subtotal=Decimal("100.00"),
                delivery_fee=Decimal("10.00"),
                total=Decimal("110.00")
            )
        )

    run_test(db, "Invalid Order User ID", invalid_order_user)

    # Create one valid chunk
    db.add(
        Chunk(
            document_id=document.id,
            chunk_index=0,
            content="First chunk"
        )
    )
    db.flush()

    # Test 3: Duplicate chunk index
    def duplicate_chunk_index():
        db.add(
            Chunk(
                document_id=document.id,
                chunk_index=0,
                content="Duplicate chunk"
            )
        )

    run_test(db, "Duplicate Chunk Index", duplicate_chunk_index)

    # Test 4: Missing required title
    def missing_document_title():
        db.add(
            Document(
                title=None,
                source_type="text",
                content="Invalid document"
            )
        )

    run_test(db, "Missing Document Title", missing_document_title)

    print("\nALL DATABASE INTEGRITY TESTS PASSED!")

finally:
    # Remove all temporary test data
    db.rollback()
    db.close()

    print("Test transaction rolled back.")
