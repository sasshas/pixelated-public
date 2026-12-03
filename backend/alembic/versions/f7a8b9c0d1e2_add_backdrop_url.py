"""add backdrop_url to games

Wide artwork shown across the top of an item's page. NULL means "not looked up yet"; an empty string means it was
looked up (or removed) and there is none, so the page does not search again on every visit.

Revision ID: f7a8b9c0d1e2
Revises: e6f7a8b9c0d1
Create Date: 2026-11-26
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f7a8b9c0d1e2"
down_revision: Union[str, Sequence[str], None] = "e6f7a8b9c0d1"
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
    if _table_exists("games") and not _column_exists("games", "backdrop_url"):
        op.add_column("games", sa.Column("backdrop_url", sa.String(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "backdrop_url"):
        op.drop_column("games", "backdrop_url")
