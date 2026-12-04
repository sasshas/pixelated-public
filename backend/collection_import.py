"""Reading a collection from a file someone uploads, whatever app it came from, and adding it to the database.

Formats, worked out from the file itself (see read_import_file):
- CSV: this app's own export, CLZ Games' export, or any spreadsheet with a Title column. Column names are matched
  loosely ("Purchase Price", "purchase_price" and "PURCHASE PRICE" are the same column).
- My Game Collection backup: the Android app's backup file, a zip holding one JSON file (it is often named like
  "20261203_161938.c"), or that JSON file on its own.

Every format becomes the same list of items (dicts of games columns plus "platform", a name), which add_items saves.
"""

import csv
import io
import json
import re
import zipfile
from datetime import datetime
from typing import Optional

# A backup holds a few hundred KB of JSON; anything far bigger than this inside a zip is not one.
_MAX_UNZIPPED = 100 * 1024 * 1024

ITEM_TYPES = ("game", "console", "accessory", "misc")


class ImportFormatError(ValueError):
    """The file is not one of the formats this can import."""


# ---------------------------------------------------------------- values


def parse_price(value) -> Optional[float]:
    """"$12.50", "A$1,234.50", "AU$ 12,50", "€12,50": the number, whatever currency mark it was written with. A comma
    is the decimal point only when there is no full stop ("12,50"); otherwise it separates thousands. None for no
    price, 0 or less."""
    if value is None or str(value).strip() == "":
        return None
    text = re.sub(r"[^\d.,-]", "", str(value))
    text = text.replace(",", "") if "." in text else text.replace(",", ".")
    try:
        number = float(text)
    except ValueError:
        return None
    return number if number > 0 else None


def parse_date(value) -> Optional[str]:
    """A date in any of the usual spellings, as YYYY-MM-DD (or None)."""
    if not value or str(value).strip() == "":
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%b %d, %Y", "%d %b %Y", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # "2016-04-05 10:00:00" and the like: the date part.
    match = re.match(r"(\d{4}-\d{2}-\d{2})[ T]", text)
    return match.group(1) if match else None


def _yes(value) -> bool:
    return str(value or "").strip().lower() in ("1", "true", "yes", "y", "wishlist")


# ---------------------------------------------------------------- platforms

# Which console a platform name means, so "PS4" finds your "PlayStation 4". The same idea as the frontend's
# utils/platformCatalog.js; most specific first ("Switch 2" before "Switch", "Xbox 360" before "Xbox").
_CONSOLES = [
    (r"switch\s*2", "switch-2"),
    (r"xbox\s*series|series\s*[xs]\b", "xbox-series"),
    (r"xbox\s*one", "xbox-one"),
    (r"xbox\s*360", "xbox-360"),
    (r"(playstation|ps)\s*5", "ps5"),
    (r"(playstation|ps)\s*4", "ps4"),
    (r"(playstation|ps)\s*3", "ps3"),
    (r"(playstation|ps)\s*2", "ps2"),
    (r"(playstation|ps)\s*(1|one)\b|\bpsx\b|^playstation$", "ps1"),
    (r"\bvita\b", "ps-vita"),
    (r"\bpsp\b|playstation\s*portable", "psp"),
    (r"wii\s*u", "wii-u"),
    (r"\bwii\b", "wii"),
    (r"switch", "switch"),
    (r"new\s*3ds|\b3ds\b", "3ds"),
    (r"\bdsi?\b|nintendo\s*ds", "ds"),
    (r"game\s*boy\s*advance|\bgba\b", "gba"),
    (r"game\s*boy\s*colou?r|\bgbc\b", "gbc"),
    (r"game\s*boy|\bgb\b", "gb"),
    (r"game\s*cube|\bngc\b", "gamecube"),
    (r"nintendo\s*64|\bn64\b", "n64"),
    (r"super\s*nintendo|\bsnes\b|super\s*famicom", "snes"),
    (r"\bnes\b|famicom", "nes"),
    (r"dreamcast", "dreamcast"),
    (r"saturn", "saturn"),
    (r"mega\s*drive|genesis", "genesis"),
    (r"^xbox$|original\s*xbox", "xbox"),
]

_CONSOLE_WORDS = (
    "playstation", "xbox", "nintendo", "wii", "game boy", "gameboy", "sega", "dreamcast", "saturn", "genesis",
    "switch", "3ds", "ds", "psp", "vita", "gamecube",
)


def _plain(name: str) -> str:
    text = str(name or "").lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", text)).strip()


def _console(name: str) -> Optional[str]:
    plain = _plain(name)
    for pattern, slug in _CONSOLES:
        if re.search(pattern, plain):
            return slug
    return None


class Platforms:
    """Your platforms, found by name: the same name, else the same console. A name you don't have is added."""

    def __init__(self, db):
        self.db = db
        self.rows = [(row["id"], row["name"]) for row in db.execute("SELECT id, name FROM platforms").fetchall()]

    def find(self, name: str) -> Optional[int]:
        plain = _plain(name)
        if not plain:
            return None
        for pid, existing in self.rows:
            if _plain(existing) == plain:
                return pid
        console = _console(name)
        if console:
            for pid, existing in self.rows:
                if _console(existing) == console:
                    return pid
        return None

    def find_or_add(self, name: str) -> Optional[int]:
        name = str(name or "").strip()
        if not name:
            return None
        pid = self.find(name)
        if pid:
            return pid
        kind = "Console" if any(word in name.lower() for word in _CONSOLE_WORDS) else "Other"
        pid = self.db.execute("INSERT INTO platforms (name, type) VALUES (?, ?)", (name, kind)).lastrowid
        self.rows.append((pid, name))
        return pid


# ---------------------------------------------------------------- CSV


# Each games column and the column names it goes by, written as _plain() leaves them.
_CSV_COLUMNS = {
    "title": ("title", "name"),
    "platform": ("platform", "platform id", "system"),
    "item_type": ("type", "item type"),
    "barcode": ("barcode", "upc", "ean"),
    "region": ("region",),
    "condition": ("condition",),
    "completeness": ("completeness",),
    "purchase_price": ("purchase price", "price paid", "paid"),
    "current_value": ("value", "current value", "market value"),
    "purchase_date": ("purchase date", "date purchased", "purchased"),
    "notes": ("notes", "note"),
    "genre": ("genre", "genres"),
    "description": ("description", "plot"),
    "developer": ("developer", "developers"),
    "publisher": ("publisher", "publishers"),
    "release_date": ("release date", "released"),
    "location": ("location", "storage device", "storage"),
    "is_wishlist": ("wishlist", "is wishlist", "collection status"),
}


def items_from_csv(text: str) -> tuple[list[dict], list[str]]:
    """The items in a CSV, and a message for each row that could not be read."""
    reader = csv.DictReader(io.StringIO(text))
    headers = {_plain(h): h for h in (reader.fieldnames or []) if h}
    columns = {}
    for field, names in _CSV_COLUMNS.items():
        for name in names:
            if name in headers:
                columns[field] = headers[name]
                break
    if "title" not in columns:
        raise ImportFormatError("This CSV has no Title column.")

    items, errors = [], []
    for line, row in enumerate(reader, start=2):
        first = next(iter(row.values()), "") or ""
        if str(first).startswith("#"):
            continue

        def get(field):
            value = row.get(columns.get(field, ""), None)
            return str(value).strip() if value is not None and str(value).strip() else None

        title = get("title")
        if not title:
            errors.append(f"Line {line}: no title")
            continue
        item_type = (get("item_type") or "").lower()
        status = (get("is_wishlist") or "").lower()
        items.append({
            "title": title,
            "platform": get("platform"),
            "item_type": item_type if item_type in ITEM_TYPES else "game",
            "barcode": get("barcode"),
            "region": get("region"),
            "condition": get("condition"),
            "completeness": get("completeness"),
            "purchase_price": parse_price(get("purchase_price")),
            "current_value": parse_price(get("current_value")),
            "purchase_date": parse_date(get("purchase_date")),
            "notes": get("notes"),
            "genre": get("genre"),
            "description": get("description"),
            "developer": get("developer"),
            "publisher": get("publisher"),
            "release_date": parse_date(get("release_date")),
            "location": get("location"),
            # CLZ's Collection Status column says "Wish List" for a wishlist item.
            "is_wishlist": 1 if _yes(status) or "wish" in status else 0,
        })
    return items, errors


# ---------------------------------------------------------------- My Game Collection backup


def _mgc_date(value) -> Optional[str]:
    """My Game Collection's dates, "20160405_100000", as YYYY-MM-DD."""
    match = re.match(r"(\d{4})(\d{2})(\d{2})", str(value or ""))
    return f"{match.group(1)}-{match.group(2)}-{match.group(3)}" if match else None


def _mgc_timestamp(value) -> Optional[str]:
    """"20180430_203922" as "2018-04-30 20:39:22", the way created_at is stored."""
    match = re.match(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})$", str(value or ""))
    if not match:
        return None
    y, mo, d, h, mi, s = match.groups()
    return f"{y}-{mo}-{d} {h}:{mi}:{s}"


def _mgc_cover(url) -> Optional[str]:
    """The game's IGDB cover at the size this app uses for covers; None for the app's "no image" placeholder."""
    url = str(url or "").strip()
    if "images.igdb.com" not in url:
        return None
    return re.sub(r"/t_[^/]+/([^/.]+)\.\w+$", r"/t_cover_big/\1.jpg", url)


def _price(value) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def is_mgc_backup(data) -> bool:
    return isinstance(data, dict) and isinstance(data.get("backup"), dict) and isinstance(data["backup"].get("Game"), list)


def items_from_mgc(data: dict) -> tuple[list[dict], list[str]]:
    """The games in a My Game Collection backup. Its hardware list is not read (none of the backups seen had any)."""
    backup = data["backup"]

    def table(name):
        rows = backup.get(name)
        return rows if isinstance(rows, list) else []

    def by_id(name, field="name"):
        return {row.get("id"): row.get(field) for row in table(name)}

    def links(name, key):
        """game id -> the linked rows' ids, in the order they were added."""
        out = {}
        for row in table(name):
            out.setdefault(row.get("game_id"), []).append(row.get(key))
        return out

    platforms = by_id("Platform")
    names = {"genre": by_id("Genre"), "developer": by_id("Developer"), "publisher": by_id("Publisher")}
    linked = {
        "genre": links("GameGenre", "genre_id"),
        "developer": links("GameDeveloper", "developer_id"),
        "publisher": links("GamePublisher", "publisher_id"),
    }
    labels = {row.get("id"): row for row in table("Label")}
    game_labels = links("GameLabel", "label_id")
    friends = {
        row.get("id"): " ".join(filter(None, [row.get("first_name"), row.get("last_name")])) or "a friend"
        for row in table("Friend")
    }
    loans = {}
    for loan in table("GameLoan"):
        if not loan.get("end_of_loan"):
            loans.setdefault(loan.get("game_id"), []).append(loan)

    items, errors = [], []
    for game in table("Game"):
        title = str(game.get("name") or "").strip()
        if not title:
            errors.append(f"Game {game.get('id')}: no title")
            continue
        gid = game.get("id")

        def joined(kind):
            values = [names[kind].get(i) for i in linked[kind].get(gid, [])]
            return ", ".join(dict.fromkeys(v for v in values if v)) or None

        play_status = None
        notes = []
        codes = {labels.get(i, {}).get("code") for i in game_labels.get(gid, [])}
        if "CODE_PLAYING" in codes:
            play_status = "playing"
        elif "CODE_FINISHED" in codes:
            play_status = "completed"
        if "CODE_FAVORITE" in codes:
            notes.append("Favourite")
        for i in game_labels.get(gid, []):
            label = labels.get(i, {})
            if label.get("name") and label.get("code") not in ("CODE_PLAYING", "CODE_FINISHED", "CODE_FAVORITE"):
                notes.append(f"Label: {label['name']}")
        edition = str(game.get("edition") or "").strip()
        if edition and edition.lower() != "digital":
            notes.append(f"Edition: {edition}")
        if game.get("collector_has_digital") or edition.lower() == "digital":
            notes.append("Digital copy")
        for loan in loans.get(gid, []):
            since = _mgc_date(loan.get("start_of_loan"))
            who = friends.get(loan.get("friend_id"), "a friend")
            notes.append(f"Lent to {who}" + (f" since {since}" if since else ""))

        items.append({
            "title": title,
            "platform": platforms.get(game.get("platform_id")),
            "item_type": "game",
            "igdb_id": game.get("igdb_id") or None,
            "cover_url": _mgc_cover(game.get("image_url_large") or game.get("image_url_medium")),
            "barcode": str(game.get("barcode")).strip() if game.get("barcode") else None,
            "release_date": _mgc_date(game.get("release_date")),
            "description": game.get("description") or game.get("description_short") or None,
            "genre": joined("genre"),
            "developer": joined("developer"),
            "publisher": joined("publisher"),
            "purchase_price": _price(game.get("purchased_price")),
            "notes": "\n".join(notes) or None,
            "is_wishlist": 1 if game.get("is_wishlist_item") else 0,
            "play_status": play_status,
            "created_at": _mgc_timestamp(game.get("created_on")),
        })

    return items, errors


# ---------------------------------------------------------------- reading a file


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def _json_from_zip(content: bytes):
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile as exc:
        raise ImportFormatError("This zip file could not be opened.") from exc
    with archive:
        for info in archive.infolist():
            if info.is_dir() or info.file_size > _MAX_UNZIPPED:
                continue
            with archive.open(info) as member:
                raw = member.read(_MAX_UNZIPPED + 1)
            if len(raw) > _MAX_UNZIPPED:
                continue
            try:
                data = json.loads(_decode(raw))
            except ValueError:
                continue
            if is_mgc_backup(data):
                return data
    raise ImportFormatError("This zip file holds no collection this app can import.")


def read_import_file(filename: str, content: bytes) -> tuple[str, list[dict], list[str]]:
    """(format name, items, messages for what could not be read) for an uploaded file."""
    if not content:
        raise ImportFormatError("The file is empty.")
    if content[:2] == b"PK":
        return ("My Game Collection backup", *items_from_mgc(_json_from_zip(content)))
    text = _decode(content)
    if text.lstrip().startswith("{"):
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise ImportFormatError("This JSON file could not be read.") from exc
        if is_mgc_backup(data):
            return ("My Game Collection backup", *items_from_mgc(data))
        raise ImportFormatError("This JSON file is not a collection this app can import.")
    return ("CSV", *items_from_csv(text))


# ---------------------------------------------------------------- saving


_COLUMNS = (
    "title", "platform_id", "item_type", "igdb_id", "cover_url", "barcode", "region", "condition", "completeness",
    "purchase_price", "current_value", "purchase_date", "notes", "genre", "description", "developer", "publisher",
    "release_date", "location", "is_wishlist", "play_status", "created_at",
)


def add_items(db, items: list[dict]) -> dict:
    """Add the items to the collection. One you already had before this import (same title on the same platform, or
    the same IGDB game on it) is skipped, so importing a file twice adds nothing the second time; copies listed twice
    in the file itself are both added."""
    platforms = Platforms(db)
    had_titles = {
        (row["title"].strip().lower(), row["platform_id"])
        for row in db.execute("SELECT title, platform_id FROM games").fetchall()
        if row["title"]
    }
    had_igdb = {
        (row["igdb_id"], row["platform_id"])
        for row in db.execute("SELECT igdb_id, platform_id FROM games WHERE igdb_id IS NOT NULL").fetchall()
    }

    imported = skipped = 0
    errors = []
    for item in items:
        try:
            pid = platforms.find_or_add(item.get("platform"))
            if (item["title"].lower(), pid) in had_titles or (item.get("igdb_id") and (item["igdb_id"], pid) in had_igdb):
                skipped += 1
                continue
            values = dict(item, platform_id=pid)
            columns = [c for c in _COLUMNS if values.get(c) is not None]
            db.execute(
                f"INSERT INTO games ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
                tuple(values[c] for c in columns),
            )
            imported += 1
        except Exception as exc:
            errors.append(f"{item.get('title')}: {exc}")
    db.commit()
    return {"imported": imported, "skipped_duplicates": skipped, "errors": errors}
