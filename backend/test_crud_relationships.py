
from uuid import uuid4
from decimal import Decimal
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import (
    User,
    Address,
    Category,
    MenuItem,
    Ingredient,
    Allergen,
    Order,
    OrderItem,
    Payment,
    RestaurantTable,
    Reservation,
    Conversation,
    Message,
    Document,
    Chunk,
)


def check(condition, message):
    assert condition, message
    print(f"PASS: {message}")


# Unique values prevent conflicts with existing database records.
marker = uuid4().hex[:10]

connection = engine.connect()
transaction = connection.begin()
db = Session(bind=connection)

try:
    # --------------------------------------------------
    # 1. CREATE: User and Address
    # --------------------------------------------------

    user = User(
        full_name="Test User",
        email=f"test_{marker}@example.com",
        password_hash="test_password_hash",
        phone="01000000000",
    )

    address = Address(
        label="Home",
        city="Cairo",
        street="Test Street",
        building="10",
        details="Test address",
        is_default=True,
    )

    user.addresses.append(address)

    db.add(user)
    db.flush()

    check(user.id is not None, "User created")
    check(address.id is not None, "Address created")
    check(address.user_id == user.id, "User-Address relationship")
    check(address.user == user, "Address back-reference")

    # --------------------------------------------------
    # 2. CREATE: Category, Ingredient, Allergen, MenuItem
    # --------------------------------------------------

    category = Category(
        name=f"Test Category {marker}",
        description="Test category description",
        is_active=True,
    )

    ingredient = Ingredient(
        name=f"Test Ingredient {marker}",
        description="Test ingredient",
    )

    allergen = Allergen(
        name=f"Test Allergen {marker}",
        description="Test allergen",
    )

    menu_item = MenuItem(
        name=f"Test Meal {marker}",
        description="Test menu item",
        price=Decimal("150.00"),
        is_available=True,
        preparation_time=15,
        category=category,
    )

    menu_item.ingredients.append(ingredient)
    menu_item.allergens.append(allergen)

    db.add(menu_item)
    db.flush()

    check(menu_item.id is not None, "Menu item created")
    check(menu_item.category == category, "MenuItem-Category relationship")
    check(menu_item in category.menu_items, "Category back-reference")
    check(ingredient in menu_item.ingredients, "MenuItem-Ingredient relationship")
    check(menu_item in ingredient.menu_items, "Ingredient back-reference")
    check(allergen in menu_item.allergens, "MenuItem-Allergen relationship")
    check(menu_item in allergen.menu_items, "Allergen back-reference")

    # --------------------------------------------------
    # 3. CREATE: Order, OrderItem, Payment
    # --------------------------------------------------

    order = Order(
        user=user,
        address=address,
        status="pending",
        subtotal=Decimal("150.00"),
        delivery_fee=Decimal("20.00"),
        total=Decimal("170.00"),
        notes="Test order",
    )

    order_item = OrderItem(
        menu_item=menu_item,
        quantity=1,
        unit_price=Decimal("150.00"),
    )

    order.items.append(order_item)

    payment = Payment(
        amount=Decimal("170.00"),
        method="cash",
        status="pending",
        transaction_id=f"test_{marker}",
    )

    order.payments.append(payment)

    db.add(order)
    db.flush()

    check(order.id is not None, "Order created")
    check(order_item.id is not None, "Order item created")
    check(payment.id is not None, "Payment created")
    check(order.user == user, "Order-User relationship")
    check(order.address == address, "Order-Address relationship")
    check(order_item.order == order, "OrderItem back-reference")
    check(order_item.menu_item == menu_item, "OrderItem-MenuItem relationship")
    check(payment.order == order, "Order-Payment relationship")

    # --------------------------------------------------
    # 4. CREATE: Restaurant Table and Reservation
    # --------------------------------------------------

    table = RestaurantTable(
        table_number=900000 + int(marker[:5], 16) % 100000,
        capacity=4,
        location="Test Area",
        is_active=True,
    )

    reservation = Reservation(
        user=user,
        table=table,
        reservation_date=datetime.now(timezone.utc),
        guests_count=2,
        status="pending",
        notes="Test reservation",
    )

    db.add(reservation)
    db.flush()

    check(table.id is not None, "Restaurant table created")
    check(reservation.id is not None, "Reservation created")
    check(reservation.user == user, "Reservation-User relationship")
    check(reservation.table == table, "Reservation-Table relationship")
    check(reservation in user.reservations, "User-Reservation back-reference")
    check(reservation in table.reservations, "Table-Reservation back-reference")

    # --------------------------------------------------
    # 5. CREATE: Conversation and Messages
    # --------------------------------------------------

    conversation = Conversation(
        user=user,
        title="Test Conversation",
    )

    message_1 = Message(
        role="user",
        content="Hello",
    )

    message_2 = Message(
        role="assistant",
        content="Hello! How can I help?",
    )

    conversation.messages.extend([message_1, message_2])

    db.add(conversation)
    db.flush()

    message_ids = [message_1.id, message_2.id]

    check(conversation.id is not None, "Conversation created")
    check(message_1.id is not None, "First message created")
    check(message_2.id is not None, "Second message created")
    check(message_1.conversation == conversation, "Message back-reference")
    check(len(conversation.messages) == 2, "Conversation-Messages relationship")

    # --------------------------------------------------
    # 6. CREATE: Document and Chunks
    # --------------------------------------------------

    document = Document(
        title=f"Test Document {marker}",
        source="test_source",
        source_type="text",
        content="This is a test document.",
    )

    chunk_1 = Chunk(
        chunk_index=0,
        content="First test chunk",
        token_count=3,
    )

    chunk_2 = Chunk(
        chunk_index=1,
        content="Second test chunk",
        token_count=3,
    )

    document.chunks.extend([chunk_1, chunk_2])

    db.add(document)
    db.flush()

    document_id = document.id
    chunk_ids = [chunk_1.id, chunk_2.id]

    check(document.id is not None, "Document created")
    check(len(document.chunks) == 2, "Document-Chunks relationship")
    check(chunk_1.document == document, "Chunk back-reference")

    # --------------------------------------------------
    # 7. READ: Retrieve records from database
    # --------------------------------------------------

    saved_user = db.get(User, user.id)
    saved_order = db.get(Order, order.id)
    saved_menu_item = db.get(MenuItem, menu_item.id)
    saved_document = db.get(Document, document_id)

    check(saved_user is not None, "User retrieved")
    check(saved_order is not None, "Order retrieved")
    check(saved_menu_item is not None, "Menu item retrieved")
    check(saved_document is not None, "Document retrieved")

    # --------------------------------------------------
    # 8. UPDATE: Modify existing records
    # --------------------------------------------------

    user.full_name = "Updated Test User"
    order.status = "confirmed"
    menu_item.price = Decimal("175.00")

    db.flush()
    db.refresh(user)
    db.refresh(order)
    db.refresh(menu_item)

    check(user.full_name == "Updated Test User", "User updated")
    check(order.status == "confirmed", "Order status updated")
    check(menu_item.price == Decimal("175.00"), "Menu item price updated")

    # --------------------------------------------------
    # 9. DELETE: Test delete-orphan behavior
    # --------------------------------------------------

    order.items.remove(order_item)
    db.flush()

    check(
        db.get(OrderItem, order_item.id) is None,
        "OrderItem deleted through delete-orphan",
    )

    # Delete conversation and verify message cascade
    db.delete(conversation)
    db.flush()

    check(
        db.get(Conversation, conversation.id) is None,
        "Conversation deleted",
    )

    check(
        all(db.get(Message, message_id) is None for message_id in message_ids),
        "Messages deleted through ORM cascade",
    )

    # Delete document and verify chunk cascade
    db.delete(document)
    db.flush()

    check(
        db.get(Document, document_id) is None,
        "Document deleted",
    )

    check(
        all(db.get(Chunk, chunk_id) is None for chunk_id in chunk_ids),
        "Chunks deleted through ORM cascade",
    )

    print("\nALL CRUD & RELATIONSHIP TESTS PASSED!")

except Exception:
    print("\nCRUD & RELATIONSHIP TEST FAILED!")
    raise

finally:
    # Roll back every test operation.
    db.close()
    transaction.rollback()
    connection.close()

    print("Test transaction rolled back.")
