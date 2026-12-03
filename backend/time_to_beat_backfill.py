"""Fills in how long each game takes to beat in the background, so posters show their times without each game's page
being opened.

Shortly after the app starts, and then every few hours, it looks up times for games that have none yet (NULL): IGDB
players' times, else HowLongToBeat's (lookup_time_to_beat), one game at a time a couple of seconds apart. Games with
no times anywhere are saved as {} so they aren't asked about again. Times saved in the meantime (the item's page looked
them up) are kept. When lookups keep failing (IGDB isn't set up and HowLongToBeat can't be reached), the run stops and
the rest wait for the next one.

A game added to the collection or wishlist has its times looked up straight away (fill_soon).

Set TIME_TO_BEAT_BACKFILL=0 to turn it all off."""

import asyncio
import json
import logging
import os
from typing import Optional

from .database import dict_from_row, get_db
from .services.lookup_service import lookup_time_to_beat

logger = logging.getLogger("pixelated.time_to_beat_backfill")

_FIRST_RUN_DELAY = 60  # seconds after start-up (after the score and play mode fills have started)
_EVERY = 6 * 60 * 60  # seconds between runs
_PAUSE = 2  # seconds between games
_GIVE_UP_AFTER = 5  # failed lookups in a row before the run stops

_task: Optional[asyncio.Task] = None
_one_offs: set = set()  # lookups for newly added games, kept so they aren't dropped before they finish


def _enabled() -> bool:
    return os.environ.get("TIME_TO_BEAT_BACKFILL", "1").strip().lower() not in ("0", "false", "no", "off")


def _games_to_fill(game_id: Optional[int] = None) -> list:
    """Games whose times were never looked up (just this one, with game_id)."""
    query = """
        SELECT id, title, igdb_id FROM games
        WHERE COALESCE(item_type, 'game') = 'game'
          AND TRIM(COALESCE(title, '')) != ''
          AND time_to_beat IS NULL
    """
    params: tuple = ()
    if game_id is not None:
        query += " AND id = ?"
        params = (game_id,)
    with get_db() as db:
        rows = db.execute(query + " ORDER BY id", params).fetchall()
    return [dict_from_row(row) for row in rows]


def _save(game_id: int, times: dict) -> bool:
    """Save times for a game that still has none. True when saved."""
    with get_db() as db:
        cursor = db.execute(
            "UPDATE games SET time_to_beat = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND time_to_beat IS NULL",
            (json.dumps(times), game_id),
        )
        db.commit()
        return cursor.rowcount > 0


async def _fill(games: list) -> int:
    """Look up and save times for these games. Returns how many were saved."""
    saved = 0
    failed = 0
    for i, game in enumerate(games):
        if i:
            await asyncio.sleep(_PAUSE)
        try:
            times = await lookup_time_to_beat(game["title"], game.get("igdb_id"))
        except Exception:
            logger.warning("Time to beat lookup failed for game %s", game["id"], exc_info=True)
            times = None
        if times is None:
            # Couldn't be reached: left NULL to be tried again, and the run stops if it keeps happening.
            failed += 1
            if failed >= _GIVE_UP_AFTER:
                break
            continue
        failed = 0
        if _save(game["id"], times):
            saved += 1
    return saved


async def fill_time_to_beat() -> int:
    """One pass over the games that have no times. Returns how many were saved."""
    return await _fill(_games_to_fill())


async def _fill_new(game_id: int) -> None:
    try:
        await _fill(_games_to_fill(game_id))
    except Exception:
        logger.warning("Time to beat lookup failed for new game %s", game_id, exc_info=True)


def fill_soon(game_id: int) -> None:
    """Look up a newly added game's times now, in the background."""
    if not _enabled():
        return
    task = asyncio.get_running_loop().create_task(_fill_new(game_id))
    _one_offs.add(task)
    task.add_done_callback(_one_offs.discard)


async def _run_forever() -> None:
    await asyncio.sleep(_FIRST_RUN_DELAY)
    while True:
        try:
            saved = await fill_time_to_beat()
            if saved:
                logger.info("Filled in times to beat for %s games", saved)
        except Exception:
            logger.error("Time to beat fill failed", exc_info=True)
        await asyncio.sleep(_EVERY)


def start() -> None:
    global _task
    if not _enabled():
        return
    if _task is None or _task.done():
        _task = asyncio.get_running_loop().create_task(_run_forever())


def stop() -> None:
    global _task
    if _task is not None:
        _task.cancel()
        _task = None
    for task in list(_one_offs):
        task.cancel()
