"""Downloads covers that are still links to another site (IGDB and the like) into the uploads folder, in the background,
so every cover loads from this server, works without the internet and is kept with the uploads folder.

Adding or editing a game already saves its cover here (lookup_service.cache_remote_cover); this is for the rest: games
brought in by an import (fill_soon right after it) and any older cover whose download failed. It also runs shortly
after the app starts and then every few hours. A game whose cover is changed in the meantime keeps the new one. A link
that can't be downloaded keeps working as a link and isn't tried again until the app restarts. When downloads keep
failing (the internet is down), the run stops and the rest wait for the next one.

Set COVER_BACKFILL=0 to turn it all off."""

import asyncio
import logging
import os
from typing import Optional

from .database import dict_from_row, get_db
from .services.lookup_service import cache_remote_cover

logger = logging.getLogger("pixelated.cover_backfill")

_FIRST_RUN_DELAY = 90  # seconds after start-up (after the other fills have started)
_EVERY = 6 * 60 * 60  # seconds between runs
_PAUSE = 0.5  # seconds between covers
_GIVE_UP_AFTER = 5  # failed downloads in a row before the run stops

_task: Optional[asyncio.Task] = None
_one_offs: set = set()  # runs started by an import, kept so they aren't dropped before they finish
_lock = asyncio.Lock()  # one run at a time, so a cover is never downloaded twice at once
_failed: set = set()  # links that couldn't be downloaded since the app started


def _enabled() -> bool:
    return os.environ.get("COVER_BACKFILL", "1").strip().lower() not in ("0", "false", "no", "off")


def _games_to_fill() -> list:
    """Games whose cover is still a link to another site."""
    with get_db() as db:
        rows = db.execute(
            """
            SELECT id, cover_url FROM games
            WHERE cover_url LIKE 'http://%' OR cover_url LIKE 'https://%'
            ORDER BY id
            """
        ).fetchall()
    return [dict_from_row(row) for row in rows if row["cover_url"] not in _failed]


def _save(game_id: int, remote: str, local: str) -> bool:
    """Point the game (and its matching image) at the downloaded cover, unless its cover was changed meanwhile."""
    with get_db() as db:
        cursor = db.execute(
            "UPDATE games SET cover_url = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND cover_url = ?",
            (local, game_id, remote),
        )
        if cursor.rowcount:
            db.execute(
                "UPDATE item_images SET image_url = ? WHERE game_id = ? AND image_url = ?", (local, game_id, remote)
            )
        db.commit()
        return cursor.rowcount > 0


async def _fill(games: list) -> int:
    """Download these games' covers. Returns how many were saved."""
    saved = 0
    failed = 0
    for i, game in enumerate(games):
        if i:
            await asyncio.sleep(_PAUSE)
        remote = game["cover_url"]
        local = await cache_remote_cover(remote)
        if not local or not local.startswith("/uploads/"):
            _failed.add(remote)
            failed += 1
            if failed >= _GIVE_UP_AFTER:
                break
            continue
        failed = 0
        if _save(game["id"], remote, local):
            saved += 1
    return saved


async def fill_covers() -> int:
    """One pass over the covers that are still links. Returns how many were downloaded."""
    async with _lock:
        return await _fill(_games_to_fill())


async def _fill_after_import() -> None:
    try:
        saved = await fill_covers()
        if saved:
            logger.info("Downloaded %s imported covers", saved)
    except Exception:
        logger.warning("Cover download after an import failed", exc_info=True)


def fill_soon() -> None:
    """Download the covers that are still links now, in the background (after an import)."""
    if not _enabled():
        return
    task = asyncio.get_running_loop().create_task(_fill_after_import())
    _one_offs.add(task)
    task.add_done_callback(_one_offs.discard)


async def _run_forever() -> None:
    await asyncio.sleep(_FIRST_RUN_DELAY)
    while True:
        try:
            saved = await fill_covers()
            if saved:
                logger.info("Downloaded %s covers", saved)
        except Exception:
            logger.error("Cover download failed", exc_info=True)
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
