
from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Address(Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    label: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    street: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    building: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    details: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    is_default: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    user = relationship("User", back_populates="addresses")
    orders = relationship(
        "Order",
        back_populates="address"
    )
