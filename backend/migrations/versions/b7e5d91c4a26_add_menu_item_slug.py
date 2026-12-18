"""Add a stable source key to menu items.

Revision ID: b7e5d91c4a26
Revises: ae41bd4edc23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e5d91c4a26"
down_revision: Union[str, Sequence[str], None] = "ae41bd4edc23"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "menu_items",
        sa.Column("slug", sa.String(length=150), nullable=True),
    )
    op.create_unique_constraint(
        "uq_menu_items_slug",
        "menu_items",
        ["slug"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_menu_items_slug",
        "menu_items",
        type_="unique",
    )
    op.drop_column("menu_items", "slug")
