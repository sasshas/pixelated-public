"""add play_status to games

Where you are with a game: "playing", "completed", "paused" or "dropped". NULL means none set yet (the collection's
Backlog pill).

Revision ID: d3e4f5a6b7c8
Revises: c2d3e4f5a6b7
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d3e4f5a6b7c8"
down_revision: Union[str, Sequence[str], None] = "c2d3e4f5a6b7"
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
    if _table_exists("games") and not _column_exists("games", "play_status"):
        op.add_column("games", sa.Column("play_status", sa.String(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "play_status"):
        op.drop_column("games", "play_status")
