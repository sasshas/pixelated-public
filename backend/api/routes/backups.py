"""Settings -> Backup: the saved backups of the database (backend/backups.py)."""

import asyncio
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ... import backups
from ..security import require_admin_access

router = APIRouter()


class BackupSettingsUpdate(BaseModel):
    auto: bool | None = None
    frequency: Literal["daily", "weekly"] | None = None


def _fail(exc: Exception, status: int = 400):
    if isinstance(exc, FileNotFoundError):
        status = 404
    raise HTTPException(status_code=status, detail={"code": "backup_failed", "message": str(exc)})


async def save_backup_first(kind: str, before: str) -> dict:
    """Save a backup before something that changes a lot of the collection (an import, clearing the database). If it
    cannot be saved, that change does not go ahead either."""
    try:
        return await asyncio.to_thread(backups.create_backup, kind)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "backup_failed", "message": f"Could not save a backup before {before}: {exc}"},
        )


def _state() -> dict:
    return {
        "folder": str(backups.backup_dir()),
        "settings": backups.get_backup_settings(),
        "backups": backups.list_backups(),
    }


# Plain (not async) routes: FastAPI runs them in a worker thread, so a backup or restore never blocks the server.
@router.get("/api/backups")
def backup_state(_admin: None = Depends(require_admin_access)):
    return _state()


@router.post("/api/backups/settings")
def update_backup_settings(payload: BackupSettingsUpdate, _admin: None = Depends(require_admin_access)):
    try:
        backups.set_backup_settings(auto=payload.auto, frequency=payload.frequency)
    except backups.BackupError as exc:
        _fail(exc)
    return _state()


@router.post("/api/backups")
def backup_now(_admin: None = Depends(require_admin_access)):
    try:
        return backups.create_backup("manual")
    except Exception as exc:
        _fail(exc, 500)


@router.post("/api/backups/{name}/restore")
def restore_backup(name: str, _admin: None = Depends(require_admin_access)):
    try:
        return backups.restore_backup(name)
    except backups.BackupError as exc:
        _fail(exc)
    except FileNotFoundError as exc:
        _fail(exc)
    except Exception as exc:
        _fail(exc, 500)


@router.delete("/api/backups/{name}")
def delete_backup(name: str, _admin: None = Depends(require_admin_access)):
    try:
        backups.delete_backup(name)
    except (backups.BackupError, FileNotFoundError) as exc:
        _fail(exc)
    return {"ok": True}


@router.get("/api/backups/{name}/download")
def download_backup(name: str, _admin: None = Depends(require_admin_access)):
    try:
        path = backups.backup_path(name)
    except (backups.BackupError, FileNotFoundError) as exc:
        _fail(exc, 404)
    return FileResponse(
        str(path),
        media_type="application/octet-stream",
        filename=name,
        headers={"Cache-Control": "no-store"},
    )
