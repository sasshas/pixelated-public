"""add scores to games

Review scores shown on an item's page (Metacritic, IGDB critics and players, RAWG players), stored as JSON. NULL
means "not looked up yet"; "{}" means it was looked up and nothing was found, so the page does not search again on
every visit.

Revision ID: a9b0c1d2e3f4
Revises: f7a8b9c0d1e2
Create Date: 2026-11-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a9b0c1d2e3f4"
down_revision: Union[str, Sequence[str], None] = "f7a8b9c0d1e2"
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
    if _table_exists("games") and not _column_exists("games", "scores"):
        op.add_column("games", sa.Column("scores", sa.Text(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "scores"):
        op.drop_column("games", "scores")
