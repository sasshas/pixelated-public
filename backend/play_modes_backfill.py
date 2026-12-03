"""Fills in how each game plays (single player, co-op, multiplayer, perspective) in the background, so the
collection's play filters work without each game's page being opened.

Shortly after the app starts, and then every few hours, it looks up play modes for games that have none yet (NULL).
Games that know their IGDB game are asked about two hundred at a time; the rest are searched by title, one at a time
a second apart. Play modes saved in the meantime (the item's page looked them up, or they were typed in) are kept.

A game added to the collection or wishlist has its play modes looked up straight away (fill_soon).

Set PLAY_MODES_BACKFILL=0 to turn it all off."""

import asyncio
import json
import logging
import os
from typing import Optional

from .database import dict_from_row, get_db
from .services.lookup_service import lookup_play_mode_games, lookup_play_modes, play_modes_from_igdb

logger = logging.getLogger("pixelated.play_modes_backfill")

_FIRST_RUN_DELAY = 45  # seconds after start-up
_EVERY = 6 * 60 * 60  # seconds between runs
_PAUSE = 1  # seconds between title searches

_task: Optional[asyncio.Task] = None
_one_offs: set = set()  # lookups for newly added games, kept so they aren't dropped before they finish


def _enabled() -> bool:
    return os.environ.get("PLAY_MODES_BACKFILL", "1").strip().lower() not in ("0", "false", "no", "off")


def _known_igdb_id(game: dict) -> Optional[int]:
    """The game's IGDB id, or the one its times to beat were found for."""
    if game.get("igdb_id"):
        return int(game["igdb_id"])
    try:
        found = json.loads(game.get("time_to_beat") or "{}").get("igdb_id")
        return int(found) if found else None
    except (TypeError, ValueError, AttributeError):
        return None


def _games_to_fill(game_id: Optional[int] = None) -> list:
    """Games whose play modes were never looked up (just this one, with game_id)."""
    query = """
        SELECT g.id, g.title, g.igdb_id, g.time_to_beat, p.name AS platform_name FROM games g
        LEFT JOIN platforms p ON g.platform_id = p.id
        WHERE COALESCE(g.item_type, 'game') = 'game'
          AND TRIM(COALESCE(g.title, '')) != ''
          AND g.play_modes IS NULL
    """
    params: tuple = ()
    if game_id is not None:
        query += " AND g.id = ?"
        params = (game_id,)
    with get_db() as db:
        rows = db.execute(query + " ORDER BY g.id", params).fetchall()
    return [dict_from_row(row) for row in rows]


def _save(game_id: int, play_modes: dict) -> bool:
    """Save play modes for a game that still has none. True when saved."""
    with get_db() as db:
        cursor = db.execute(
            "UPDATE games SET play_modes = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND play_modes IS NULL",
            (json.dumps(play_modes), game_id),
        )
        db.commit()
        return cursor.rowcount > 0


async def _fill(games: list) -> int:
    """Look up and save play modes for these games. Returns how many were saved."""
    saved = 0
    by_id = [g for g in games if _known_igdb_id(g)]
    by_title = [g for g in games if not _known_igdb_id(g)]

    if by_id:
        found = await lookup_play_mode_games(_known_igdb_id(g) for g in by_id)
        if found is None:
            return 0  # IGDB isn't set up or couldn't be reached: try again on the next run
        for game in by_id:
            igdb_id = _known_igdb_id(game)
            igdb_game = found.get(igdb_id)
            modes = play_modes_from_igdb(igdb_game, game.get("platform_name") or "") if igdb_game else {}
            if modes:
                modes["igdb_id"] = igdb_id
            if _save(game["id"], modes):
                saved += 1

    for i, game in enumerate(by_title):
        if i:
            await asyncio.sleep(_PAUSE)
        try:
            modes = await lookup_play_modes(game["title"], None, game.get("platform_name") or "")
        except Exception:
            logger.warning("Play modes lookup failed for game %s", game["id"], exc_info=True)
            continue
        if modes is None:
            break  # IGDB isn't set up or couldn't be reached
        if _save(game["id"], modes):
            saved += 1
    return saved


async def fill_play_modes() -> int:
    """One pass over the games that have no play modes. Returns how many were saved."""
    return await _fill(_games_to_fill())


async def _fill_new(game_id: int) -> None:
    try:
        await _fill(_games_to_fill(game_id))
    except Exception:
        logger.warning("Play modes lookup failed for new game %s", game_id, exc_info=True)


def fill_soon(game_id: int) -> None:
    """Look up a newly added game's play modes now, in the background."""
    if not _enabled():
        return
    task = asyncio.get_running_loop().create_task(_fill_new(game_id))
    _one_offs.add(task)
    task.add_done_callback(_one_offs.discard)


async def _run_forever() -> None:
    await asyncio.sleep(_FIRST_RUN_DELAY)
    while True:
        try:
            saved = await fill_play_modes()
            if saved:
                logger.info("Filled in play modes for %s games", saved)
        except Exception:
            logger.error("Play modes fill failed", exc_info=True)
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
