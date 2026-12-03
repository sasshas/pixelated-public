"""look up missing overviews

A game's page now looks up its overview (IGDB's summary, else RAWG's description) when it has none. Its description
is NULL until then; "" means it was looked up and neither has one, so the page doesn't search again on every visit.
Games saved before this with a blank description are set back to NULL here, so each is looked up once.

Revision ID: 0d1e2f3a4b5c
Revises: 9c0d1e2f3a4b
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0d1e2f3a4b5c"
down_revision: Union[str, Sequence[str], None] = "9c0d1e2f3a4b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    return name in inspector.get_table_names()


def upgrade() -> None:
    if _table_exists("games"):
        op.execute(
            "UPDATE games SET description = NULL "
            "WHERE description IS NOT NULL AND TRIM(description) = '' AND COALESCE(item_type, 'game') = 'game'"
        )


def downgrade() -> None:
    # NULL and "" both show no overview, so there is nothing to put back.
    pass
