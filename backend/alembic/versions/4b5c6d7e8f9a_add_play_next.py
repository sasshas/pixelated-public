"""add play_next to games

A backlog game's place in the Play Next queue: 1 is the next one to play. NULL means it isn't queued. The game keeps
no play_status, so it is still in the Backlog.

Revision ID: 4b5c6d7e8f9a
Revises: 3a4b5c6d7e8f
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4b5c6d7e8f9a"
down_revision: Union[str, Sequence[str], None] = "3a4b5c6d7e8f"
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
    if _table_exists("games") and not _column_exists("games", "play_next"):
        op.add_column("games", sa.Column("play_next", sa.Integer(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "play_next"):
        op.drop_column("games", "play_next")
