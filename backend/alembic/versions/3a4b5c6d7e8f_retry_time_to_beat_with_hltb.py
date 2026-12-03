"""look up time to beat again, now with HowLongToBeat

Games IGDB has no times for are now looked up on HowLongToBeat as well. This clears the games saved with no times
("{}") back to NULL so each game's page looks once more, on both, on its next visit.

Revision ID: 3a4b5c6d7e8f
Revises: 2f3a4b5c6d7e
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3a4b5c6d7e8f"
down_revision: Union[str, Sequence[str], None] = "2f3a4b5c6d7e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return False
    return column in {col["name"] for col in inspector.get_columns(table)}


def upgrade() -> None:
    if _column_exists("games", "time_to_beat"):
        op.execute("UPDATE games SET time_to_beat = NULL WHERE time_to_beat = '{}'")


def downgrade() -> None:
    # Nothing to undo: the cleared rows are looked up again.
    pass
