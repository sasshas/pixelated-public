"""add age_rating to games

The game's Australian Classification (G, PG, M, MA15+, R18+, RC), from IGDB's age ratings, shown beside the release
date as on Popcornhour. NULL means "not looked up yet"; "" means it was looked up and IGDB has no Australian rating,
so the page does not search again on every visit.

Revision ID: f8a9b0c1d2e3
Revises: e7f8a9b0c1d2
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f8a9b0c1d2e3"
down_revision: Union[str, Sequence[str], None] = "e7f8a9b0c1d2"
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
    if _table_exists("games") and not _column_exists("games", "age_rating"):
        op.add_column("games", sa.Column("age_rating", sa.String(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "age_rating"):
        op.drop_column("games", "age_rating")
