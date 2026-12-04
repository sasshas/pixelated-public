import csv
import io
import os
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from ... import cover_backfill
from ...collection_import import ImportFormatError, add_items, read_import_file
from ...database import get_db
from .backups import save_backup_first

router = APIRouter()

DEFAULT_UPLOADS_DIR = "/app/uploads" if Path("/app").exists() else str(Path(__file__).resolve().parents[3] / "uploads")
UPLOADS_DIR = os.getenv("UPLOADS_DIR", DEFAULT_UPLOADS_DIR)
os.makedirs(UPLOADS_DIR, exist_ok=True)


@router.post("/api/upload/cover")
async def upload_cover(file: UploadFile = File(...)):
    import mimetypes
    import uuid

    max_size = 5 * 1024 * 1024
    allowed = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    content_type = file.content_type or ""
    if content_type not in allowed:
        raise HTTPException(
            status_code=400,
            detail={"code": "bad_request", "message": "Only JPEG, PNG, WebP and GIF images are allowed."},
        )

    data = await file.read()
    if len(data) > max_size:
        raise HTTPException(
            status_code=413,
            detail={"code": "payload_too_large", "message": "File exceeds 5 MB limit."},
        )

    ext = mimetypes.guess_extension(content_type) or ".jpg"
    if ext == ".jpe":
        ext = ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOADS_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(data)
    return {"url": f"/uploads/{filename}"}


@router.post("/api/import")
async def import_collection(file: UploadFile = File(...)):
    """Import a collection from a CSV (this app's export, CLZ Games' or any with a Title column) or a My Game
    Collection backup; which one it is comes from the file itself (see collection_import.read_import_file)."""
    content = await file.read()
    try:
        fmt, items, unread = read_import_file(file.filename or "", content)
    except ImportFormatError as exc:
        raise HTTPException(status_code=400, detail={"code": "bad_request", "message": str(exc)})
    if not items:
        raise HTTPException(
            status_code=400, detail={"code": "bad_request", "message": f"No items found in this {fmt}."}
        )

    await save_backup_first("before-import", "the import")
    with get_db() as db:
        result = add_items(db, items)
    if result["imported"]:
        # Their covers are still links to IGDB and the like; download them here without making the import wait.
        cover_backfill.fill_soon()
    errors = unread + result["errors"]
    return {**result, "format": fmt, "errors": errors[:50] or None}


@router.get("/api/export/csv")
async def export_csv():
    with get_db() as db:
        cursor = db.execute(
            """
            SELECT g.title, p.name as platform, g.item_type, g.region, g.condition,
                   g.completeness, g.barcode, g.purchase_price, g.current_value,
                   g.purchase_date, g.location, g.notes, g.developer, g.publisher,
                   g.genre, g.is_wishlist
            FROM games g
            LEFT JOIN platforms p ON g.platform_id = p.id
            ORDER BY p.name, g.title
            """
        )
        rows = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Title",
            "Platform",
            "Type",
            "Region",
            "Condition",
            "Completeness",
            "Barcode",
            "Purchase Price",
            "Current Value",
            "Purchase Date",
            "Location",
            "Notes",
            "Developer",
            "Publisher",
            "Genre",
            "Wishlist",
        ]
    )
    for row in rows:
        writer.writerow(list(row))
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=pixelated_export.csv"},
    )

