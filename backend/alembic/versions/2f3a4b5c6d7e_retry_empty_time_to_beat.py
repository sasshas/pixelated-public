"""look up time to beat again for games saved with none

Until now a time-to-beat lookup that failed (IGDB busy or rate-limited, or not reachable) was saved as "{}", the same
as "IGDB has no times", so the game's page never asked again. Failures are no longer saved; this clears the old "{}"
rows back to NULL so each game's page looks once more on its next visit.

Revision ID: 2f3a4b5c6d7e
Revises: 1e2f3a4b5c6d
Create Date: 2026-11-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2f3a4b5c6d7e"
down_revision: Union[str, Sequence[str], None] = "1e2f3a4b5c6d"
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
