"""add trailer_key to games

The YouTube id of a game's trailer, played from the "Watch trailer" button on its page. NULL means "not looked up
yet"; an empty string means it was looked up and there is none, so the page does not search again on every visit.

Revision ID: b1c2d3e4f5a6
Revises: a9b0c1d2e3f4
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b1c2d3e4f5a6"
down_revision: Union[str, Sequence[str], None] = "a9b0c1d2e3f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    return name in inspector.get_table_names()


def _column_exists(table: str, column: str) -> bool:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    return column in {col["name"] for col in inspector.get_columns(table)}


def upgrade() -> None:
    if _table_exists("games") and not _column_exists("games", "trailer_key"):
        op.add_column("games", sa.Column("trailer_key", sa.String(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "trailer_key"):
        op.drop_column("games", "trailer_key")
