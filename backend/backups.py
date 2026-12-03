"""Local backups of the whole database: one file per backup, in a `backups` folder beside games.db (so in Docker it sits
in the same mapped /app/data folder). Set BACKUP_DIR to keep them somewhere else.

 - A backup is made with SQLite's online backup API, so it is safe while the app is in use, then opened and checked
   before it gets its final name. A half-written file never counts.
 - Automatic backups run on a timer in the server's scheduler (daily or weekly). Old ones are thinned out: the newest 7,
   then one per week for 4 more weeks. Every other kind keeps its newest 10.
 - A backup is also saved before every import, before the database is cleared, and before a restore, so a restore can
   be undone.
 - A restore copies the backup into the live database (again with the backup API, so open connections stay valid),
   then brings it up to the current schema.

A backup holds everything in the database, including the provider keys saved in Settings. Treat the files like the
database itself. Uploaded images (the uploads folder) are not part of a backup.
"""

from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .database import get_app_meta_many, set_app_meta
from .db.session import engine, get_database_url

logger = logging.getLogger("pixelated.backups")

KINDS = ("manual", "auto", "before-restore", "before-import", "before-clear")
FREQUENCIES = ("daily", "weekly")

# collectabase-20261129T062000Z-auto.db (the time is UTC). Also the only shape a backup file name may have.
_NAME = re.compile(r"^collectabase-(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z-(" + "|".join(KINDS) + r")\.db$")

KEEP_AUTO_RECENT = 7
KEEP_AUTO_WEEKLY = 4
KEEP_OTHER = 10
_PERIOD = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}
# A few minutes of slack so a daily backup does not drift later each day.
_SLACK = timedelta(minutes=10)

# One backup or restore at a time.
_lock = threading.RLock()


class BackupError(Exception):
    pass


def live_db_path() -> Path:
    url = get_database_url()
    if not url.startswith("sqlite:///"):
        raise BackupError("Backups need a SQLite database")
    return Path(url.replace("sqlite:///", "", 1))


def backup_dir() -> Path:
    custom = os.getenv("BACKUP_DIR", "").strip()
    return Path(custom).resolve() if custom else live_db_path().parent / "backups"


def _parse_name(name: str) -> dict | None:
    m = _NAME.match(name)
    if not m:
        return None
    y, mo, d, h, mi, s, kind = m.groups()
    return {"kind": kind, "created_at": f"{y}-{mo}-{d}T{h}:{mi}:{s}Z"}


def _name_for(at: datetime, kind: str) -> str:
    return f"collectabase-{at.strftime('%Y%m%dT%H%M%SZ')}-{kind}.db"


def _created(info: dict) -> datetime:
    return datetime.strptime(info["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def backup_path(name: str) -> Path:
    """Full path of an existing backup. Raises on anything that is not a plain backup file name."""
    if not _parse_name(name):
        raise BackupError("Not a backup file name")
    path = backup_dir() / name
    if not path.is_file():
        raise FileNotFoundError("That backup no longer exists")
    return path


def list_backups() -> list[dict]:
    """Newest first."""
    folder = backup_dir()
    if not folder.is_dir():
        return []
    out = []
    for entry in folder.iterdir():
        parsed = _parse_name(entry.name)
        if parsed and entry.is_file():
            out.append({"name": entry.name, **parsed, "size": entry.stat().st_size})
    return sorted(out, key=lambda b: b["created_at"], reverse=True)


def _verify(path: Path) -> None:
    """Opens the file and confirms it is a healthy collection database. Raises if not."""
    con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    try:
        check = con.execute("PRAGMA quick_check").fetchone()
        if not check or check[0] != "ok":
            raise BackupError(f"Backup failed its integrity check: {check[0] if check else 'no answer'}")
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'games'").fetchone():
            raise BackupError("Backup does not contain a collection")
    except sqlite3.DatabaseError as exc:
        raise BackupError(f"Not a readable database: {exc}") from exc
    finally:
        con.close()


def _copy_database(source: Path, dest: Path) -> None:
    src = sqlite3.connect(source.as_posix())
    dst = sqlite3.connect(dest.as_posix())
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def _create(kind: str) -> dict:
    if kind not in KINDS:
        raise BackupError("Unknown backup kind")
    folder = backup_dir()
    folder.mkdir(parents=True, exist_ok=True)
    at = datetime.now(timezone.utc).replace(microsecond=0)
    while (folder / _name_for(at, kind)).exists():
        at += timedelta(seconds=1)
    name = _name_for(at, kind)
    partial = folder / f"{name}.partial"
    try:
        _copy_database(live_db_path(), partial)
        _verify(partial)
        os.replace(partial, folder / name)
    except Exception:
        partial.unlink(missing_ok=True)
        raise
    info = {"name": name, **_parse_name(name), "size": (folder / name).stat().st_size}
    logger.info("[backup] created %s (%s bytes)", name, info["size"])
    _prune()
    return info


def create_backup(kind: str = "manual") -> dict:
    with _lock:
        return _create(kind)


def backups_to_prune(all_backups: list[dict]) -> list[str]:
    """Which backups to delete, given all of them (newest first)."""
    drop = []
    weeks: set[int] = set()
    autos = [b for b in all_backups if b["kind"] == "auto"]
    for i, b in enumerate(autos):
        if i < KEEP_AUTO_RECENT:
            continue
        week = int(_created(b).timestamp() // (7 * 24 * 3600))
        if week not in weeks and len(weeks) < KEEP_AUTO_WEEKLY:
            weeks.add(week)
        else:
            drop.append(b["name"])
    for kind in KINDS:
        if kind == "auto":
            continue
        drop.extend(b["name"] for b in [b for b in all_backups if b["kind"] == kind][KEEP_OTHER:])
    return drop


def _prune() -> None:
    for name in backups_to_prune(list_backups()):
        (backup_dir() / name).unlink(missing_ok=True)
        logger.info("[backup] pruned %s", name)


def delete_backup(name: str) -> None:
    with _lock:
        backup_path(name).unlink()
    logger.info("[backup] deleted %s", name)


def _upgrade_schema() -> None:
    """Bring a restored (possibly older) database up to the current schema."""
    from alembic import command
    from alembic.config import Config

    alembic_ini = Path(__file__).resolve().parent / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("script_location", str((alembic_ini.parent / "alembic").resolve()))
    cfg.set_main_option("sqlalchemy.url", get_database_url())
    command.upgrade(cfg, "head")


def restore_backup(name: str) -> dict:
    """Replace the live database with a backup. The current data is backed up first ("before-restore"), and the backup
    settings in force now are kept rather than rolled back with the data."""
    with _lock:
        source = backup_path(name)
        _verify(source)
        safety = _create("before-restore")
        settings = get_backup_settings()
        engine.dispose()
        _copy_database(source, live_db_path())
        engine.dispose()
        _upgrade_schema()
        set_backup_settings(**settings)
    logger.info("[backup] restored %s (previous data saved as %s)", name, safety["name"])
    return {"restored": name, "safety": safety}


# ---------- settings ----------


def get_backup_settings() -> dict:
    meta = get_app_meta_many(["backup_auto", "backup_frequency"])
    return {
        "auto": meta.get("backup_auto", "1") != "0",  # on unless switched off
        "frequency": "weekly" if meta.get("backup_frequency") == "weekly" else "daily",
    }


def set_backup_settings(auto: bool | None = None, frequency: str | None = None) -> dict:
    if auto is not None:
        set_app_meta("backup_auto", "1" if auto else "0")
    if frequency is not None:
        if frequency not in FREQUENCIES:
            raise BackupError("Frequency must be daily or weekly")
        set_app_meta("backup_frequency", frequency)
    return get_backup_settings()


# ---------- schedule ----------


def run_scheduled_backup(now: datetime | None = None) -> dict | None:
    """Makes an automatic backup if one is due. Safe to call often."""
    settings = get_backup_settings()
    if not settings["auto"]:
        return None
    now = now or datetime.now(timezone.utc)
    last = next((b for b in list_backups() if b["kind"] == "auto"), None)
    if last and now - _created(last) < _PERIOD[settings["frequency"]] - _SLACK:
        return None
    return create_backup("auto")


def scheduled_backup_job() -> None:
    try:
        run_scheduled_backup()
    except Exception:
        logger.exception("[backup] automatic backup failed")
