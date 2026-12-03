"""add walkthrough to games

The chapters of the game's walkthrough in IGN's guide, each with a link to its page, stored as JSON. NULL means "not
looked up yet"; "{}" means it was looked up and IGN has no walkthrough for it, so the page does not search again on
every visit.

Revision ID: e7f8a9b0c1d2
Revises: d3e4f5a6b7c8
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e7f8a9b0c1d2"
down_revision: Union[str, Sequence[str], None] = "d3e4f5a6b7c8"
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
    if _table_exists("games") and not _column_exists("games", "walkthrough"):
        op.add_column("games", sa.Column("walkthrough", sa.Text(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "walkthrough"):
        op.drop_column("games", "walkthrough")
