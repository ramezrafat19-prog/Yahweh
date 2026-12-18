from pydantic import ValidationError

from app.schemas.user import UserCreate


def test_user_create_accepts_password_with_12_characters():
    user = UserCreate(
        full_name="Test User",
        email="test@example.com",
        password="123456789012",
    )

    assert user.password.get_secret_value() == "123456789012"


def test_user_create_rejects_password_shorter_than_12_characters():
    try:
        UserCreate(
            full_name="Test User",
            email="test@example.com",
            password="12345678901",
        )
    except ValidationError as error:
        messages = [issue["msg"] for issue in error.errors()]
        assert any("Password must contain at least 12 characters" in message for message in messages)
    else:
        raise AssertionError("Short password was accepted")
