"""prices in Australian dollars

Everything in the app is now in AUD. Amounts people typed in (purchase prices, values, wishlist maximums, manual price
entries, lots) were always meant as AUD and are left as they are; only the market prices the app fetched were in euros
(PriceCharting's US prices converted to EUR, and eBay Germany's), so those are converted:

- price_catalog: loose/cib/new_eur become loose/cib/new_aud, worked out again from the US prices kept beside them.
- price_history: eur_rate becomes aud_rate (the rate a fetched price was converted to AUD at); fetched rows
  (PriceCharting, eBay) are converted from EUR to AUD.
- games.current_value: converted too, but only where it is the item's latest fetched price (it was filled in
  automatically); a value you typed in yourself is left alone.

The exchange rates are today's from frankfurter.dev when it can be reached, else a recent fixed rate. Prices fetched
from now on use the day's rate.

Revision ID: 9c0d1e2f3a4b
Revises: f8a9b0c1d2e3
Create Date: 2026-11-28
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c0d1e2f3a4b"
down_revision: Union[str, Sequence[str], None] = "f8a9b0c1d2e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Used when frankfurter.dev can't be reached (rates of late 2026, near enough for prices that are refreshed anyway).
_FALLBACK_USD_AUD = 1.50
_FALLBACK_EUR_AUD = 1.64
_FETCHED_SOURCES = ("pricecharting", "ebay")


def _rate(base: str, fallback: float) -> float:
    try:
        import httpx

        res = httpx.get(f"https://api.frankfurter.dev/v1/latest?from={base}&to=AUD", timeout=5, follow_redirects=True)
        rate = float(res.json()["rates"]["AUD"])
        return rate if rate > 0 else fallback
    except Exception:
        return fallback


def _columns(table: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {col["name"] for col in inspector.get_columns(table)}


def _rename(table: str, old: str, new: str) -> None:
    op.execute(f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")


def upgrade() -> None:
    catalog = _columns("price_catalog")
    history = _columns("price_history")
    games = _columns("games")
    needs_catalog = "loose_eur" in catalog
    needs_history = "eur_rate" in history
    if not needs_catalog and not needs_history:
        return

    usd_aud = _rate("USD", _FALLBACK_USD_AUD) if needs_catalog else _FALLBACK_USD_AUD
    eur_aud = _rate("EUR", _FALLBACK_EUR_AUD) if needs_history else _FALLBACK_EUR_AUD
    bind = op.get_bind()

    if needs_history:
        sources = ", ".join(f"'{s}'" for s in _FETCHED_SOURCES)
        if "current_value" in games:
            # An item's value that is its latest fetched price was filled in from that price: convert it with it.
            bind.execute(
                sa.text(
                    f"""
                    UPDATE games SET current_value = ROUND(current_value * :rate, 2)
                    WHERE current_value IS NOT NULL AND current_value = (
                        SELECT ph.loose_price FROM price_history ph
                        WHERE ph.game_id = games.id AND ph.source IN ({sources})
                          AND NOT EXISTS (
                              SELECT 1 FROM price_history later
                              WHERE later.game_id = ph.game_id
                                AND (later.fetched_at > ph.fetched_at
                                     OR (later.fetched_at = ph.fetched_at AND later.id > ph.id))
                          )
                    )
                    """
                ),
                {"rate": eur_aud},
            )
        bind.execute(
            sa.text(
                f"""
                UPDATE price_history SET
                    loose_price = ROUND(loose_price * :rate, 2),
                    complete_price = ROUND(complete_price * :rate, 2),
                    new_price = ROUND(new_price * :rate, 2),
                    eur_rate = ROUND(COALESCE(eur_rate, 1.0) * :rate, 4)
                WHERE source IN ({sources})
                """
            ),
            {"rate": eur_aud},
        )
        _rename("price_history", "eur_rate", "aud_rate")

    if needs_catalog:
        for size in ("loose", "cib", "new"):
            _rename("price_catalog", f"{size}_eur", f"{size}_aud")
        bind.execute(
            sa.text(
                """
                UPDATE price_catalog SET
                    loose_aud = ROUND(loose_usd * :rate, 2),
                    cib_aud = ROUND(cib_usd * :rate, 2),
                    new_aud = ROUND(new_usd * :rate, 2)
                """
            ),
            {"rate": usd_aud},
        )


def downgrade() -> None:
    # The names go back; the amounts stay in AUD (converting back would need the rates of the day).
    if "loose_aud" in _columns("price_catalog"):
        for size in ("loose", "cib", "new"):
            _rename("price_catalog", f"{size}_aud", f"{size}_eur")
    if "aud_rate" in _columns("price_history"):
        _rename("price_history", "aud_rate", "eur_rate")
