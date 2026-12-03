"""add play_modes to games

How a game plays, from IGDB: single player, local (couch) and online co-op and multiplayer with their most players,
split-screen, LAN, and the player perspective (first person, third person, ...), stored as JSON. NULL means "not
looked up yet"; "{}" means it was looked up and IGDB knows nothing, so the page does not search again on every visit.

Revision ID: 1e2f3a4b5c6d
Revises: 0d1e2f3a4b5c
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1e2f3a4b5c6d"
down_revision: Union[str, Sequence[str], None] = "0d1e2f3a4b5c"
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
    if _table_exists("games") and not _column_exists("games", "play_modes"):
        op.add_column("games", sa.Column("play_modes", sa.Text(), nullable=True))


def downgrade() -> None:
    if _table_exists("games") and _column_exists("games", "play_modes"):
        op.drop_column("games", "play_modes")
