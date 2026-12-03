"""add time_to_beat to games

How long a game takes to beat (main story, with extras, 100%), from IGDB players' submissions, stored as JSON in
hours. NULL means "not looked up yet"; "{}" means it was looked up and nothing was found, so the page does not search
again on every visit.

Revision ID: c2d3e4f5a6b7
Revises: b1c2d3e4f5a6
Create Date: 2026-11-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2d3e4f5a6b7"
down_revision: Union[str, Sequence[str], None] = "b1c2d3e4f5a6"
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
    if _table_exists("games") and not _column_exists("games", "time_to_beat"):
        op.add_column("games", sa.Column("time_to_beat", sa.Text(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "time_to_beat"):
        op.drop_column("games", "time_to_beat")
