"""Fills in review scores in the background, so posters show their Metascore without each game's page being opened.

Shortly after the app starts, and then every few hours, it looks up scores for games that have none yet, and asks
Metacritic for games whose saved scores were looked up before Metacritic itself was asked. One game at a time, a few
seconds apart. OpenCritic is left to the item's page (it has a small daily limit): games filled in here are marked
to ask it on their next visit.

A game added to the collection or wishlist has its scores looked up straight away (fill_soon), rather than waiting
for the next run.

Set SCORE_BACKFILL=0 to turn it all off."""

import asyncio
import json
import logging
import os
from typing import Optional

from .database import dict_from_row, get_db
from .services.lookup_service import _metacritic_scores, lookup_scores

logger = logging.getLogger("pixelated.score_backfill")

_FIRST_RUN_DELAY = 30  # seconds after start-up
_EVERY = 6 * 60 * 60  # seconds between runs
_PAUSE = 3  # seconds between games

_task: Optional[asyncio.Task] = None
_one_offs: set = set()  # lookups for newly added games, kept so they aren't dropped before they finish


def _enabled() -> bool:
    return os.environ.get("SCORE_BACKFILL", "1").strip().lower() not in ("0", "false", "no", "off")


def _parse(raw) -> Optional[dict]:
    if raw is None or raw == "":
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _games_to_fill() -> list:
    """Games with no scores, or with scores Metacritic itself hasn't been asked about."""
    with get_db() as db:
        rows = db.execute(
            """
            SELECT id, title, igdb_id, scores FROM games
            WHERE COALESCE(item_type, 'game') = 'game'
              AND TRIM(COALESCE(title, '')) != ''
              AND (scores IS NULL OR scores = ''
                   OR (scores NOT LIKE '%"metacritic":%' AND scores NOT LIKE '%"metacritic_checked":%'))
            ORDER BY id
            """
        ).fetchall()
    return [dict_from_row(row) for row in rows]


def _save(game_id: int, looked_up: dict, full: bool) -> None:
    """Save what was found. Scores saved in the meantime (the item's page looked them up) are kept, with only
    Metacritic's added."""
    with get_db() as db:
        row = db.execute("SELECT scores FROM games WHERE id = ?", (game_id,)).fetchone()
        if not row:
            return
        current = _parse(row["scores"])
        if current is None and full:
            scores = looked_up
        else:
            scores = dict(current or {})
            scores.update({k: v for k, v in looked_up.items() if k.startswith("metacritic")})
        db.execute(
            "UPDATE games SET scores = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (json.dumps(scores), game_id),
        )
        db.commit()


async def _fill(game: dict) -> bool:
    """Look up one game's scores: all of them when it has none, else just Metacritic's. True when saved."""
    try:
        if _parse(game["scores"]) is None:
            looked_up = await lookup_scores(game["title"], game.get("igdb_id"), opencritic=False)
            full = True
        else:
            looked_up = await _metacritic_scores(game["title"])
            full = False
        # Metacritic couldn't be reached: leave the game as it is, to be tried on the next run.
        if "metacritic_checked" not in looked_up:
            return False
        _save(game["id"], looked_up, full)
        return True
    except Exception:
        logger.warning("Score lookup failed for game %s", game["id"], exc_info=True)
        return False


async def fill_scores() -> int:
    """One pass over the games that need scores. Returns how many were saved."""
    saved = 0
    for game in _games_to_fill():
        if await _fill(game):
            saved += 1
        await asyncio.sleep(_PAUSE)
    return saved


async def _fill_new(game_id: int) -> None:
    with get_db() as db:
        row = db.execute(
            "SELECT id, title, igdb_id, scores, item_type FROM games WHERE id = ?", (game_id,)
        ).fetchone()
    game = dict_from_row(row) if row else None
    if game and (game.get("item_type") or "game") == "game" and str(game.get("title") or "").strip():
        await _fill(game)


def fill_soon(game_id: int) -> None:
    """Look up a newly added game's scores now, in the background, so its poster has a score by the time the list
    is next loaded."""
    if not _enabled():
        return
    task = asyncio.get_running_loop().create_task(_fill_new(game_id))
    _one_offs.add(task)
    task.add_done_callback(_one_offs.discard)


async def _run_forever() -> None:
    await asyncio.sleep(_FIRST_RUN_DELAY)
    while True:
        try:
            saved = await fill_scores()
            if saved:
                logger.info("Filled in review scores for %s games", saved)
        except Exception:
            logger.error("Score fill failed", exc_info=True)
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
