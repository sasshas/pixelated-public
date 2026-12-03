import asyncio
from typing import Optional
import hashlib
import html
import json
import mimetypes
import os
from pathlib import Path
import re
import time
import unicodedata
from datetime import datetime, timezone
from urllib.parse import quote
from urllib.parse import urlparse

import httpx

from .price.providers.ebay import get_ebay_token
from ..database import get_app_meta_many


CONSOLE_IMAGE_MAP = {
    "nes": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/NES-Console-Set.jpg/320px-NES-Console-Set.jpg",
    "nintendo entertainment system": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/82/NES-Console-Set.jpg/320px-NES-Console-Set.jpg",
    "snes": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/31/SNES-Mod1-Console-Set.jpg/320px-SNES-Mod1-Console-Set.jpg",
    "super nintendo": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/31/SNES-Mod1-Console-Set.jpg/320px-SNES-Mod1-Console-Set.jpg",
    "super nintendo entertainment system": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/31/SNES-Mod1-Console-Set.jpg/320px-SNES-Mod1-Console-Set.jpg",
    "nintendo 64": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/Nintendo-64-wController-L.jpg/320px-Nintendo-64-wController-L.jpg",
    "n64": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/Nintendo-64-wController-L.jpg/320px-Nintendo-64-wController-L.jpg",
    "gamecube": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/46/GameCube-Console-Set.jpg/320px-GameCube-Console-Set.jpg",
    "nintendo gamecube": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/46/GameCube-Console-Set.jpg/320px-GameCube-Console-Set.jpg",
    "wii": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/13/Wii-Console.jpg/240px-Wii-Console.jpg",
    "wii u": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/76/Wii_U_Console_and_Gamepad.png/320px-Wii_U_Console_and_Gamepad.png",
    "nintendo switch": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/98/Nintendo-Switch-wJoyCons-L-R-LR.jpg/320px-Nintendo-Switch-wJoyCons-L-R-LR.jpg",
    "nintendo switch 2": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/98/Nintendo-Switch-wJoyCons-L-R-LR.jpg/320px-Nintendo-Switch-wJoyCons-L-R-LR.jpg",
    "game boy": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Nintendo_Gameboy.jpg/200px-Nintendo_Gameboy.jpg",
    "game boy color": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/5d/Nintendo-Game-Boy-Color-FL.jpg/220px-Nintendo-Game-Boy-Color-FL.jpg",
    "game boy advance": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7b/Nintendo-Game-Boy-Advance-FL.jpg/250px-Nintendo-Game-Boy-Advance-FL.jpg",
    "nintendo ds": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/76/Nintendo-DS-Lite-Black-Open.jpg/250px-Nintendo-DS-Lite-Black-Open.jpg",
    "nintendo 3ds": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8e/Nintendo-3DS-AquaOpen.jpg/250px-Nintendo-3DS-AquaOpen.jpg",
    "playstation": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9b/PlayStation-SCPH-1000-with-Controller.jpg/320px-PlayStation-SCPH-1000-with-Controller.jpg",
    "playstation 2": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/96/PlayStation_2-Set.jpg/320px-PlayStation_2-Set.jpg",
    "playstation 3": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a6/PlayStation_3.png/320px-PlayStation_3.png",
    "playstation 4": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/bc/PlayStation_4_and_DualShock_4.jpg/320px-PlayStation_4_and_DualShock_4.jpg",
    "playstation 5": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d9/PlayStation_5_and_DualSense.jpg/320px-PlayStation_5_and_DualSense.jpg",
    "psp": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/PSP-1000.jpg/320px-PSP-1000.jpg",
    "ps vita": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3b/PS-Vita-1101-FL.jpg/320px-PS-Vita-1101-FL.jpg",
    "xbox": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/43/Xbox-Console-Set.jpg/320px-Xbox-Console-Set.jpg",
    "xbox 360": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a5/Xbox-360-S-Console.jpg/320px-Xbox-360-S-Console.jpg",
    "xbox one": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/69/XBox-One.jpg/320px-XBox-One.jpg",
    "xbox series x/s": "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e0/Xbox_Series_X_%26_S.jpg/320px-Xbox_Series_X_%26_S.jpg",
    "sega master system": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/cb/Sega-Master-System-Set.jpg/320px-Sega-Master-System-Set.jpg",
    "sega genesis/mega drive": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Sega-Genesis-Mod1-Bare.jpg/320px-Sega-Genesis-Mod1-Bare.jpg",
    "sega saturn": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/46/Sega-Saturn-JP-Mk1-Console-Set.jpg/320px-Sega-Saturn-JP-Mk1-Console-Set.jpg",
    "sega dreamcast": "https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/Dreamcast-Console-Set.jpg/320px-Dreamcast-Console-Set.jpg",
    "sega game gear": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9e/Game-Gear-Handheld.jpg/280px-Game-Gear-Handheld.jpg",
}

CONSOLE_LOCAL_SLUG_MAP = {
    "nes": "nes",
    "nintendo entertainment system": "nes",
    "snes": "snes",
    "super nintendo": "snes",
    "super nintendo entertainment system": "snes",
    "nintendo 64": "nintendo-64",
    "n64": "nintendo-64",
    "gamecube": "gamecube",
    "nintendo gamecube": "gamecube",
    "wii": "wii",
    "wii u": "wii-u",
    "nintendo switch": "nintendo-switch",
    "nintendo switch 2": "nintendo-switch-2",
    "game boy": "game-boy",
    "game boy color": "game-boy-color",
    "game boy advance": "game-boy-advance",
    "nintendo ds": "nintendo-ds",
    "nintendo 3ds": "nintendo-3ds",
    "playstation": "playstation",
    "playstation 2": "playstation-2",
    "playstation 3": "playstation-3",
    "playstation 4": "playstation-4",
    "playstation 5": "playstation-5",
    "psp": "psp",
    "ps vita": "ps-vita",
    "xbox": "xbox",
    "xbox 360": "xbox-360",
    "xbox one": "xbox-one",
    "xbox series x/s": "xbox-series-xs",
    "sega master system": "sega-master-system",
    "sega genesis/mega drive": "sega-genesis",
    "sega saturn": "sega-saturn",
    "sega dreamcast": "sega-dreamcast",
    "sega game gear": "sega-game-gear",
}

_igdb_token_cache = {"token": None, "expires_at": 0.0, "client_id": None}
CONSOLE_ALIASES = {
    "ps5": "playstation 5",
    "ps4": "playstation 4",
    "ps3": "playstation 3",
    "ps2": "playstation 2",
    "series x": "xbox series x/s",
    "series s": "xbox series x/s",
    "xbox series x": "xbox series x/s",
    "xbox series s": "xbox series x/s",
    "xbox one s": "xbox one",
    "xbox one x": "xbox one",
}


def _normalize_platform_name(value: str) -> str:
    text = str(value or "").strip().lower()
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


_NORMALIZED_CONSOLE_IMAGE_MAP = {
    _normalize_platform_name(k): v for k, v in CONSOLE_IMAGE_MAP.items()
}
_NORMALIZED_CONSOLE_LOCAL_SLUG_MAP = {
    _normalize_platform_name(k): v for k, v in CONSOLE_LOCAL_SLUG_MAP.items()
}


def _env_any(*names: str) -> str:
    env = os.environ
    for name in names:
        for candidate in (name, name.lower(), name.upper()):
            value = env.get(candidate, "").strip()
            if value:
                return value

    lowered = {k.lower(): v for k, v in env.items()}
    for name in names:
        value = str(lowered.get(name.lower(), "")).strip()
        if value:
            return value

    meta_keys = [f"cfg:{name.lower()}" for name in names]
    meta = get_app_meta_many(meta_keys)
    for key in meta_keys:
        value = str(meta.get(key, "")).strip()
        if value:
            return value
    return ""


def _to_iso_date(value: Optional[int]) -> Optional[str]:
    if not value:
        return None
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc).date().isoformat()
    except Exception:
        return None


def _console_fallback_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "static" / "console-fallbacks"


def _console_fallback_image_files() -> list[Path]:
    base = _console_fallback_dir()
    if not base.is_dir():
        return []
    allowed_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
    files = [p for p in base.rglob("*") if p.is_file() and p.suffix.lower() in allowed_ext]
    files.sort(key=lambda p: str(p).lower())
    return files


def _console_fallback_url(path: Path) -> Optional[str]:
    base = _console_fallback_dir()
    try:
        rel = path.relative_to(base)
    except ValueError:
        return None
    encoded = "/".join(quote(part) for part in rel.parts)
    return f"/console-fallbacks/{encoded}"


def _local_console_image(slug: str, context_text: str = "") -> Optional[str]:
    if not slug:
        return None
    files = _console_fallback_image_files()
    if not files:
        return None
    allowed_ext = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}

    # 1) Exact file wins.
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        for path in files:
            if path.suffix.lower() == ext and path.stem.lower() == slug:
                return _console_fallback_url(path)

    # 2) Variant files like "<slug>-slim.png" or "<slug>-controller.png".
    normalized_context = _normalize_platform_name(context_text)
    context_tokens = set(normalized_context.split())
    variant_candidates = []
    for path in files:
        if path.suffix.lower() not in allowed_ext:
            continue
        stem = path.stem.lower()
        prefix = f"{slug}-"
        if not stem.startswith(prefix):
            continue
        suffix = stem[len(prefix):]
        if not suffix:
            continue
        tokens = [t for t in suffix.split("-") if t]
        if not tokens:
            continue
        score = 0
        if context_tokens and all(t in context_tokens for t in tokens):
            score = len(tokens) + 10
        elif context_tokens and any(t in context_tokens for t in tokens):
            score = 1
        variant_candidates.append((score, path.name, tokens, path))

    if not variant_candidates:
        return None

    variant_candidates.sort(key=lambda item: (item[0], len(item[1])), reverse=True)
    best_score, best_name, best_tokens, best_path = variant_candidates[0]
    if best_score > 0:
        return _console_fallback_url(best_path)

    # If no token matched, avoid using controller art for plain console titles.
    for _score, _filename, tokens, path in variant_candidates:
        if "controller" not in tokens:
            return _console_fallback_url(path)
    # Final fallback if only controller variant exists.
    return _console_fallback_url(best_path)


def get_console_image(platform_name: str) -> Optional[str]:
    normalized = _normalize_platform_name(platform_name)
    if not normalized:
        return None

    direct_slug = _NORMALIZED_CONSOLE_LOCAL_SLUG_MAP.get(normalized)
    if direct_slug:
        local_image = _local_console_image(direct_slug, normalized)
        if local_image:
            return local_image

    direct = _NORMALIZED_CONSOLE_IMAGE_MAP.get(normalized)
    if direct:
        return direct

    alias_target = CONSOLE_ALIASES.get(normalized)
    if alias_target:
        alias_slug = _NORMALIZED_CONSOLE_LOCAL_SLUG_MAP.get(_normalize_platform_name(alias_target))
        if alias_slug:
            local_image = _local_console_image(alias_slug, normalized)
            if local_image:
                return local_image
        alias_url = _NORMALIZED_CONSOLE_IMAGE_MAP.get(_normalize_platform_name(alias_target))
        if alias_url:
            return alias_url

    for alias, target in CONSOLE_ALIASES.items():
        if alias in normalized:
            alias_slug = _NORMALIZED_CONSOLE_LOCAL_SLUG_MAP.get(_normalize_platform_name(target))
            if alias_slug:
                local_image = _local_console_image(alias_slug, normalized)
                if local_image:
                    return local_image
            alias_url = _NORMALIZED_CONSOLE_IMAGE_MAP.get(_normalize_platform_name(target))
            if alias_url:
                return alias_url

    # Fallback: fuzzy containment (e.g. "xbox one 500gb", "xbox one wireless controller")
    for key, url in sorted(_NORMALIZED_CONSOLE_IMAGE_MAP.items(), key=lambda kv: len(kv[0]), reverse=True):
        if key and key in normalized:
            slug = _NORMALIZED_CONSOLE_LOCAL_SLUG_MAP.get(key)
            if slug:
                local_image = _local_console_image(slug, normalized)
                if local_image:
                    return local_image
            return url

    return None


def make_console_placeholder_data_url(title: str) -> str:
    safe_title = str(title or "Console").strip()[:34]
    safe_title = re.sub(r"[<>&\"']", "", safe_title) or "Console"
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="800" viewBox="0 0 600 800">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#1d4ed8"/><stop offset="100%" stop-color="#1e293b"/>'
        '</linearGradient></defs>'
        '<rect width="600" height="800" fill="url(#g)"/>'
        '<rect x="34" y="34" width="532" height="732" rx="22" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="2"/>'
        '<text x="300" y="170" text-anchor="middle" fill="#f8fafc" font-size="84">🖥️</text>'
        '<text x="300" y="250" text-anchor="middle" fill="#f1f5f9" font-family="Segoe UI, Arial, sans-serif" font-size="30" font-weight="700">CONSOLE</text>'
        f'<text x="300" y="322" text-anchor="middle" fill="#e2e8f0" font-family="Segoe UI, Arial, sans-serif" font-size="30" font-weight="700">{safe_title}</text>'
        '</svg>'
    )
    return f"data:image/svg+xml;utf8,{quote(svg)}"


def _uploads_dir() -> str:
    default_uploads = "/app/uploads" if Path("/app").exists() else str(Path(__file__).resolve().parents[2] / "uploads")
    return os.getenv("UPLOADS_DIR", default_uploads)


def _cover_extension(url: str, content_type: str) -> str:
    ctype = (content_type or "").split(";", 1)[0].strip().lower()
    if ctype in {"image/jpeg", "image/jpg"}:
        return ".jpg"
    if ctype == "image/png":
        return ".png"
    if ctype == "image/webp":
        return ".webp"
    if ctype == "image/gif":
        return ".gif"

    path_ext = Path(urlparse(url).path).suffix.lower()
    if path_ext in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        return ".jpg" if path_ext == ".jpeg" else path_ext

    guessed = (mimetypes.guess_extension(ctype) or "").lower()
    if guessed in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        return ".jpg" if guessed == ".jpeg" else guessed
    return ".jpg"


async def cache_remote_cover(url: Optional[str]) -> Optional[str]:
    """
    Cache a remote cover image locally under UPLOADS_DIR.
    Returns /uploads/... on success, otherwise original URL.
    """
    if not url:
        return url
    if not str(url).startswith(("http://", "https://")):
        return url

    try:
        uploads_dir = _uploads_dir()
        os.makedirs(uploads_dir, exist_ok=True)

        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Pixelated/1.0"}) as client:
            res = await client.get(url)
        if res.status_code >= 400:
            return url

        body = res.content or b""
        if not body or len(body) > 8 * 1024 * 1024:
            return url

        ext = _cover_extension(str(url), res.headers.get("content-type", ""))
        digest = hashlib.sha1(str(url).encode("utf-8")).hexdigest()
        filename = f"{digest}{ext}"
        path = Path(uploads_dir) / filename

        if not path.exists():
            path.write_bytes(body)

        return f"/uploads/{filename}"
    except Exception:
        return url


async def _igdb_headers(client: httpx.AsyncClient) -> Optional[dict]:
    """Request headers for the IGDB API (fetching or reusing the Twitch token), or None if IGDB isn't set up."""
    client_id = _env_any("IGDB_CLIENT_ID")
    client_secret = _env_any("IGDB_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None

    now = time.time()
    token_valid = (
        _igdb_token_cache.get("token")
        and _igdb_token_cache.get("expires_at", 0) > now
        and _igdb_token_cache.get("client_id") == client_id
    )
    if token_valid:
        access_token = _igdb_token_cache["token"]
    else:
        token_response = await client.post(
            "https://id.twitch.tv/oauth2/token",
            params={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "client_credentials",
            },
        )
        token_data = token_response.json()
        access_token = token_data.get("access_token")
        expires_in = token_data.get("expires_in", 0)
        if not access_token:
            return None
        _igdb_token_cache["token"] = access_token
        _igdb_token_cache["client_id"] = client_id
        _igdb_token_cache["expires_at"] = now + max(int(expires_in) - 60, 0)

    return {"Client-ID": client_id, "Authorization": f"Bearer {access_token}"}


# What the add page needs of an IGDB game. The developer/publisher flags say which company is which; without them
# neither is ever found.
_IGDB_LOOKUP_FIELDS = (
    "name,first_release_date,genres.name,platforms.name,platforms.abbreviation,cover.image_id,summary,"
    "involved_companies.company.name,involved_companies.developer,involved_companies.publisher"
)
_IGDB_LOOKUP_LIMIT = 20


def _igdb_lookup_result(game: dict) -> dict:
    """One IGDB game as the add page shows it: platforms are names (platform_list adds IGDB's short names)."""
    image_id = (game.get("cover") or {}).get("image_id")
    companies = game.get("involved_companies") or []

    def company(role: str) -> Optional[str]:
        return next((c["company"]["name"] for c in companies if c.get(role) and c.get("company")), None)

    platform_list = []
    for platform in game.get("platforms") or []:
        name = str((platform or {}).get("name") or "").strip()
        if name:
            platform_list.append({"name": name, "abbr": (platform.get("abbreviation") or name).strip()})
    return {
        "source": "igdb",
        "igdb_id": game.get("id"),
        "title": game.get("name"),
        "release_date": _to_iso_date(game.get("first_release_date")),
        "genre": ", ".join([g.get("name", "") for g in game.get("genres") or [] if g.get("name")]),
        "platforms": [p["name"] for p in platform_list],
        "platform_list": platform_list,
        "cover_url": _igdb_image(image_id, "t_cover_big"),
        "description": game.get("summary", ""),
        "developer": company("developer"),
        "publisher": company("publisher"),
    }


async def _igdb_lookup(where: str) -> dict:
    if not _env_any("IGDB_CLIENT_ID") or not _env_any("IGDB_CLIENT_SECRET"):
        return {"error": "igdb_not_configured", "results": []}
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return {"error": "igdb_token", "results": []}
            query = f"{where} fields {_IGDB_LOOKUP_FIELDS}; limit {_IGDB_LOOKUP_LIMIT};"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return {"error": f"igdb_status_{res.status_code}", "results": []}
            games = res.json() or []
    except Exception as e:
        return {"error": str(e) or "igdb_failed", "results": []}
    return {"results": [_igdb_lookup_result(g) for g in games if isinstance(g, dict) and g.get("name")], "error": None}


async def lookup_igdb_title(title: str):
    """Games on IGDB matching a title, in IGDB's order (best match first)."""
    return await _igdb_lookup(f'search "{_igdb_query_text(title)}";')


async def lookup_igdb_game(igdb_id: int):
    """One game from IGDB by its id, as lookup_igdb_title gives it, or None (with the reason in "error")."""
    found = await _igdb_lookup(f"where id = {int(igdb_id)};")
    results = found.get("results") or []
    return {"result": results[0] if results else None, "error": found.get("error") or (None if results else "not_found")}


# GameTDB: real box scans, per region, for the Nintendo systems from the Wii on and the PS3. It has no search API;
# its title lists ("ID = Title", one per line) are downloaded and searched here, and the art is on art.gametdb.com
# under the region's folder. GameCube games are in the Wii list (their IDs start with G, or D for demo discs).
_GAMETDB_SYSTEMS = {
    # system: (title list, art folder, art file type)
    "wii": ("wiitdb", "wii", "png"),
    "gamecube": ("wiitdb", "wii", "png"),
    "wiiu": ("wiiutdb", "wiiu", "jpg"),
    "ds": ("dstdb", "ds", "jpg"),
    "3ds": ("3dstdb", "3ds", "jpg"),
    "switch": ("switchtdb", "switch", "jpg"),
    "ps3": ("ps3tdb", "ps3", "jpg"),
}
# Most specific first: "Wii U" before "Wii", "3DS" before "DS", "Switch 2" (not on GameTDB) before "Switch".
_GAMETDB_PLATFORMS = (
    (re.compile(r"wii u"), "wiiu"),
    (re.compile(r"wii"), "wii"),
    (re.compile(r"game ?cube|\bngc\b|\bgcn\b"), "gamecube"),
    (re.compile(r"3ds"), "3ds"),
    (re.compile(r"\bdsi?\b"), "ds"),
    (re.compile(r"switch 2"), None),
    (re.compile(r"switch"), "switch"),
    (re.compile(r"playstation 3|\bps3\b"), "ps3"),
)
# A disc or cartridge ID's region letter (the fourth character on Nintendo systems) -> GameTDB's art folders to try.
_GAMETDB_REGION_FOLDERS = {
    "E": ("US",), "P": ("AU", "EN"), "U": ("AU", "EN"), "J": ("JA",), "K": ("KO",),
    "D": ("DE", "EN"), "F": ("FR", "EN"), "S": ("ES", "EN"), "I": ("IT", "EN"), "H": ("NL", "EN"),
    "X": ("EN",), "Y": ("EN",), "Z": ("EN",),
}
# PS3 IDs carry the region in the third letter (BLES, BLUS, BLJM).
_GAMETDB_PS3_FOLDERS = {"E": ("AU", "EN"), "U": ("US",), "J": ("JA",)}
_GAMETDB_ANY_REGION = ("AU", "EN", "US", "JA")
_GAMETDB_REGION_LABELS = {
    "AU": "PAL (AU)", "EN": "PAL", "US": "NTSC-U", "JA": "NTSC-J", "KO": "Korea",
    "DE": "PAL (DE)", "FR": "PAL (FR)", "ES": "PAL (ES)", "IT": "PAL (IT)", "NL": "PAL (NL)",
}
_GAMETDB_LIST_TTL = 7 * 24 * 60 * 60
_GAMETDB_SCAN_TTL = 24 * 60 * 60
_GAMETDB_MAX_IDS = 6
_gametdb_lists: dict = {}
_gametdb_scans: dict = {}


def gametdb_system(platform_name: str) -> Optional[str]:
    """Which GameTDB system a platform is ("wii", "gamecube", "ds", ...), or None for one GameTDB doesn't have."""
    normalized = _normalize_platform_name(platform_name)
    for pattern, system in _GAMETDB_PLATFORMS:
        if pattern.search(normalized):
            return system
    return None


def _parse_gametdb_list(text: str) -> list:
    """GameTDB's title list as (id, title) pairs; the first line is a header."""
    rows = []
    for line in str(text or "").splitlines()[1:]:
        game_id, sep, title = line.partition(" = ")
        if sep and game_id.strip() and title.strip():
            rows.append((game_id.strip(), title.strip()))
    return rows


async def _gametdb_list(name: str, client: httpx.AsyncClient) -> list:
    cached = _gametdb_lists.get(name)
    if cached and cached[0] > time.time():
        return cached[1]
    res = await client.get(f"https://www.gametdb.com/{name}.txt", params={"LANG": "EN"})
    if res.status_code >= 400:
        raise RuntimeError(f"gametdb_status_{res.status_code}")
    rows = _parse_gametdb_list(res.text)
    _gametdb_lists[name] = (time.time() + _GAMETDB_LIST_TTL, rows)
    return rows


def _gametdb_matches(rows: list, title: str, system: str) -> list:
    """The IDs in a title list for exactly this title (ignoring case and punctuation), on this system."""
    wanted = _title_key(title)
    if not wanted:
        return []
    ids = []
    for game_id, name in rows:
        if _title_key(name) != wanted:
            continue
        is_gamecube = game_id[:1] in ("G", "D")
        if system == "gamecube" and not is_gamecube or system == "wii" and is_gamecube:
            continue
        ids.append(game_id)
    return ids


def _gametdb_folders(system: str, game_id: str) -> tuple:
    """The art folders a game's box scan may be in, most likely first."""
    if system == "ps3":
        return _GAMETDB_PS3_FOLDERS.get(game_id[2:3], _GAMETDB_ANY_REGION)
    if system == "switch":
        return _GAMETDB_ANY_REGION
    return _GAMETDB_REGION_FOLDERS.get(game_id[3:4], _GAMETDB_ANY_REGION)


async def lookup_box_scans(title: str, platform_name: str) -> dict:
    """Box scans of a game from GameTDB, one per region it has, Australian and other PAL covers first.

    Returns {"system": GameTDB's system or None, "scans": [{"url", "region" (e.g. "PAL (AU)"), "folder" (e.g. "AU"),
    "gametdb_id"}], "error": None, "unsupported_platform" or why GameTDB couldn't be reached}. Only exact title matches
    count; the answer for a title and system is kept for a day."""
    system = gametdb_system(platform_name)
    if not system:
        return {"system": None, "scans": [], "error": "unsupported_platform"}
    key = (system, _title_key(title))
    if not key[1]:
        return {"system": system, "scans": [], "error": None}
    cached = _gametdb_scans.get(key)
    if cached and cached[0] > time.time():
        return cached[1]

    list_name, art_dir, ext = _GAMETDB_SYSTEMS[system]
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Pixelated/1.0"}) as client:
            ids = _gametdb_matches(await _gametdb_list(list_name, client), title, system)[:_GAMETDB_MAX_IDS]
            candidates = [
                (game_id, folder, f"https://art.gametdb.com/{art_dir}/cover/{folder}/{game_id}.{ext}")
                for game_id in ids
                for folder in _gametdb_folders(system, game_id)
            ]
            limit = asyncio.Semaphore(6)

            async def exists(url: str) -> bool:
                async with limit:
                    try:
                        res = await client.head(url)
                        return res.status_code == 200 and res.headers.get("content-type", "").startswith("image/")
                    except Exception:
                        return False

            found = await asyncio.gather(*(exists(url) for _, _, url in candidates))
    except Exception as e:
        return {"system": system, "scans": [], "error": str(e) or "gametdb_failed"}

    order = {"AU": 0, "EN": 1}
    scans = []
    seen_folders = set()
    for (game_id, folder, url), ok in zip(candidates, found):
        if ok and folder not in seen_folders:
            seen_folders.add(folder)
            scans.append({"url": url, "region": _GAMETDB_REGION_LABELS.get(folder, folder), "folder": folder,
                          "gametdb_id": game_id})
    scans.sort(key=lambda s: order.get(s["folder"], 2))
    result = {"system": system, "scans": scans, "error": None}
    _gametdb_scans[key] = (time.time() + _GAMETDB_SCAN_TTL, result)
    return result


async def lookup_rawg_title(title: str):
    key = _env_any("RAWG_API_KEY", "RAWG_KEY")
    if not key:
        return {"error": "RAWG key not configured", "results": []}

    try:
        async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Pixelated/1.0"}) as client:
            response = await client.get(
                "https://api.rawg.io/api/games",
                params={
                    "key": key,
                    "search": title,
                    "search_precise": "true",
                    "page_size": 8,
                },
            )
        if response.status_code >= 400:
            return {"error": f"rawg_status_{response.status_code}", "results": []}

        payload = response.json() if response.content else {}
        games = payload.get("results", []) if isinstance(payload, dict) else []
        results = []
        for game in games[:8]:
            rawg_id = game.get("id")
            slug = game.get("slug")
            platforms = []
            for platform in game.get("platforms", []):
                name = ((platform or {}).get("platform") or {}).get("name")
                if name:
                    platforms.append(name)
            genres = ", ".join([g.get("name", "") for g in game.get("genres", []) if g.get("name")])
            results.append(
                {
                    "source": "rawg",
                    "rawg_id": rawg_id,
                    "title": game.get("name"),
                    "release_date": game.get("released"),
                    "genre": genres,
                    "platforms": platforms,
                    "cover_url": game.get("background_image"),
                    "rawg_url": f"https://rawg.io/games/{slug}" if slug else None,
                    # Scores: Metacritic's critic score (0-100) and RAWG players' average (0-5).
                    "metacritic": game.get("metacritic"),
                    "rating": game.get("rating"),
                    "ratings_count": game.get("ratings_count"),
                }
            )
        return {"results": results, "error": None}
    except Exception as e:
        return {"error": str(e), "results": []}


async def lookup_rawg_details(rawg_id: int):
    """Developer, publisher and description for one RAWG game. RAWG's search results leave these out, so a
    picked result is filled in from its own page: one request per game added, not one per search result."""
    key = _env_any("RAWG_API_KEY", "RAWG_KEY")
    if not key:
        return {"error": "RAWG key not configured"}

    try:
        async with httpx.AsyncClient(timeout=12, headers={"User-Agent": "Pixelated/1.0"}) as client:
            response = await client.get(f"https://api.rawg.io/api/games/{int(rawg_id)}", params={"key": key})
        if response.status_code >= 400:
            return {"error": f"rawg_status_{response.status_code}"}

        game = response.json() if response.content else {}
        if not isinstance(game, dict):
            return {"error": "rawg_bad_response"}

        def names(field: str) -> Optional[str]:
            found = [str((c or {}).get("name") or "").strip() for c in game.get(field) or []]
            return ", ".join(n for n in found if n) or None

        return {
            "rawg_id": game.get("id"),
            "developer": names("developers"),
            "publisher": names("publishers"),
            "description": str(game.get("description_raw") or "").strip() or None,
            "error": None,
        }
    except Exception as e:
        return {"error": str(e)}


def _igdb_query_text(value: str) -> str:
    """A title made safe to put inside an IGDB query string."""
    return str(value or "").replace("\\", " ").replace('"', " ").strip()


async def _igdb_backdrop(title: str, igdb_id: Optional[int]) -> Optional[str]:
    """Wide artwork for a game from IGDB: official artwork first, else a screenshot."""
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            query = f"{where} fields name,artworks.image_id,screenshots.image_id; limit 5;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            for game in res.json() or []:
                for key in ("artworks", "screenshots"):
                    image_id = next((a.get("image_id") for a in game.get(key) or [] if a.get("image_id")), None)
                    if image_id:
                        return f"https://images.igdb.com/igdb/image/upload/t_1080p/{image_id}.jpg"
    except Exception:
        return None
    return None


async def _rawg_backdrop(title: str) -> Optional[str]:
    """RAWG's background_image is a wide screenshot or key art."""
    results = (await lookup_rawg_title(title)).get("results") or []
    return next((r.get("cover_url") for r in results if r.get("cover_url")), None)


async def lookup_backdrop(title: str, igdb_id: Optional[int] = None) -> Optional[str]:
    """A wide picture for the top of an item's page, or None. IGDB first, then RAWG; needs one of them set up."""
    if not title and not igdb_id:
        return None
    return await _igdb_backdrop(title, igdb_id) or await _rawg_backdrop(title)


def _title_key(value: str) -> str:
    """A title reduced to lower-case letters and digits, for telling whether a search result is the same game."""
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def _pick_match(results: list, title: str, name_field: str):
    """The search result with exactly this title, or failing that the first whose title starts with it. Scores are
    only worth showing for the right game, so a merely similar result is not used."""
    wanted = _title_key(title)
    if not wanted:
        return None
    for candidate in results:
        if _title_key(candidate.get(name_field)) == wanted:
            return candidate
    for candidate in results:
        if _title_key(candidate.get(name_field)).startswith(wanted):
            return candidate
    return None


def _score(value) -> Optional[float]:
    """A positive number rounded to one decimal, or None."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(number, 1) if number > 0 else None


async def _igdb_scores(title: str, igdb_id: Optional[int]) -> dict:
    """IGDB's critic score (an average of published reviews) and its players' score, both out of 100."""
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return {}
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            query = f"{where} fields name,aggregated_rating,aggregated_rating_count,rating,rating_count; limit 8;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return {}
            games = res.json() or []
    except Exception:
        return {}
    game = (games[0] if games else None) if igdb_id else _pick_match(games, title, "name")
    if not game:
        return {}
    found = {}
    critics = _score(game.get("aggregated_rating"))
    if critics:
        found["igdb_critics"] = critics
        found["igdb_critics_count"] = game.get("aggregated_rating_count") or None
    users = _score(game.get("rating"))
    if users:
        found["igdb_users"] = users
        found["igdb_users_count"] = game.get("rating_count") or None
    return {k: v for k, v in found.items() if v}


async def _rawg_scores(title: str) -> dict:
    """Metacritic's critic score (out of 100) and RAWG players' average (out of 5), from RAWG."""
    game = _pick_match((await lookup_rawg_title(title)).get("results") or [], title, "title")
    if not game:
        return {}
    found = {}
    metacritic = _score(game.get("metacritic"))
    if metacritic:
        found["metacritic"] = metacritic
    rating = _score(game.get("rating"))
    if rating and (game.get("ratings_count") or 0) > 0:
        found["rawg"] = rating
        found["rawg_count"] = game.get("ratings_count")
        if game.get("rawg_url"):
            found["rawg_url"] = game["rawg_url"]
    return found


def _trailer_rank(name: str) -> int:
    """Which of a game's videos to play: a launch or official trailer first, then any trailer, then a teaser, then
    anything else (gameplay, interviews)."""
    name = str(name or "").lower()
    if "launch trailer" in name or "official trailer" in name:
        return 0
    if "trailer" in name and "teaser" not in name:
        return 1
    if "teaser" in name:
        return 2
    return 3


async def lookup_trailer(title: str, igdb_id: Optional[int] = None) -> Optional[str]:
    """The YouTube id of a game's trailer from IGDB (its videos are YouTube videos), or None. The game is the one with
    this IGDB id, or else the search result with the same title."""
    if not title and not igdb_id:
        return None
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            query = f"{where} fields name,videos.name,videos.video_id; limit 8;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            games = res.json() or []
    except Exception:
        return None
    game = (games[0] if games else None) if igdb_id else _pick_match(games, title, "name")
    videos = [v for v in (game or {}).get("videos") or [] if v.get("video_id")]
    if not videos:
        return None
    return min(videos, key=lambda v: _trailer_rank(v.get("name")))["video_id"]


def _hours(seconds) -> Optional[float]:
    """A positive number of seconds as hours (to two decimals), or None."""
    try:
        value = float(seconds)
    except (TypeError, ValueError):
        return None
    return round(value / 3600, 2) if value > 0 else None


_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S)
_BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def _sparql_string(value: str) -> str:
    """A title as a SPARQL string literal."""
    return '"' + str(value or "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'


async def _hltb_id_from_wikidata(client: httpx.AsyncClient, title: str) -> Optional[int]:
    """HowLongToBeat's id for a game (Wikidata's "HowLongToBeat ID", P2816), found by the game's English name or one
    of its other English names. HowLongToBeat's own search is only for its website, so Wikidata is asked instead.
    Raises when Wikidata can't be reached; None when no game there has this name and an id."""
    names = {title.strip(), title.strip().replace("'", "\u2019"), title.strip().replace("\u2019", "'")}
    values = " ".join(f"{_sparql_string(n)}@en" for n in names if n)
    query = (
        f"SELECT ?hltb WHERE {{ VALUES ?name {{ {values} }} "
        "{ ?item rdfs:label ?name } UNION { ?item skos:altLabel ?name } ?item wdt:P2816 ?hltb . } LIMIT 5"
    )
    res = await client.get(
        "https://query.wikidata.org/sparql",
        params={"query": query, "format": "json"},
        headers={"User-Agent": "Pixelated/1.0 (game collection manager)", "Accept": "application/sparql-results+json"},
    )
    res.raise_for_status()
    for binding in (res.json().get("results") or {}).get("bindings") or []:
        value = str((binding.get("hltb") or {}).get("value") or "")
        if value.isdigit():
            return int(value)
    return None


def _hltb_times(html: str) -> dict:
    """The times on a HowLongToBeat game page (its page data, in seconds), as lookup_time_to_beat gives them."""
    match = _NEXT_DATA.search(html or "")
    if not match:
        return {}
    try:
        data = json.loads(match.group(1))
        game = data["props"]["pageProps"]["game"]["data"]["game"][0]
    except (ValueError, KeyError, IndexError, TypeError):
        return {}
    found = {
        "main": _hours(game.get("comp_main")),
        "extra": _hours(game.get("comp_plus")),
        "complete": _hours(game.get("comp_100")),
    }
    found = {key: value for key, value in found.items() if value}
    if not found:
        return {}
    if game.get("count_comp"):
        found["count"] = int(game["count_comp"])
    return found


async def lookup_hltb_time_to_beat(title: str) -> Optional[dict]:
    """How long a game takes to beat on HowLongToBeat, in hours ("main", "extra", "complete", "count"), plus "source":
    "hltb" and "hltb_id". The game is found through Wikidata by its name, then its public HowLongToBeat page is read.
    An empty dict when it isn't found or has no times; None when Wikidata or HowLongToBeat couldn't be reached."""
    if not title:
        return {}
    try:
        async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
            hltb_id = await _hltb_id_from_wikidata(client, title)
            if not hltb_id:
                return {}
            res = await client.get(f"https://howlongtobeat.com/game/{hltb_id}", headers={"User-Agent": _BROWSER_UA})
            if res.status_code == 404:
                return {}
            if res.status_code >= 400:
                return None
            found = _hltb_times(res.text)
    except Exception:
        return None
    if not found:
        return {}
    return {**found, "source": "hltb", "hltb_id": hltb_id}


async def lookup_time_to_beat(title: str, igdb_id: Optional[int] = None) -> Optional[dict]:
    """IGDB players' times (lookup_igdb_time_to_beat), or else HowLongToBeat's (lookup_hltb_time_to_beat) when IGDB
    has none for the game or isn't set up. None when neither could be reached, so the page asks again later."""
    found = await lookup_igdb_time_to_beat(title, igdb_id)
    if found:
        return found
    hltb = await lookup_hltb_time_to_beat(title)
    if hltb:
        return hltb
    if found is None or hltb is None:
        return None
    return {}


async def lookup_igdb_time_to_beat(title: str, igdb_id: Optional[int] = None) -> Optional[dict]:
    """How long a game takes to beat, from the times IGDB's players have submitted, in hours: "main" (the story,
    without notable extras), "extra" (with some side content) and "complete" (100%), plus "count" (how many
    submissions) and "igdb_id" (the game they're for). The game is the one with this IGDB id, or else the search result
    with the same title. An empty dict when the game isn't found or nobody has submitted times. None when IGDB isn't
    set up or couldn't be reached (an error, or its rate limit), so the item's page asks again on a later visit rather
    than saving "no times"."""
    if not title and not igdb_id:
        return {}
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            if not igdb_id:
                query = f'search "{_igdb_query_text(title)}"; fields name; limit 8;'
                res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
                if res.status_code >= 400:
                    return None
                match = _pick_match(res.json() or [], title, "name")
                if not match or not match.get("id"):
                    return {}
                igdb_id = match["id"]
            # IGDB keeps these apart from the game (game_id is a plain number, not a link that can be expanded).
            query = f"where game_id = {int(igdb_id)}; fields hastily,normally,completely,count; limit 1;"
            res = await client.post("https://api.igdb.com/v4/game_time_to_beats", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            rows = res.json() or []
    except Exception:
        return None
    row = rows[0] if rows and isinstance(rows[0], dict) else {}
    found = {
        "main": _hours(row.get("hastily")),
        "extra": _hours(row.get("normally")),
        "complete": _hours(row.get("completely")),
    }
    found = {key: value for key, value in found.items() if value}
    if not found:
        return {}
    if row.get("count"):
        found["count"] = int(row["count"])
    found["igdb_id"] = int(igdb_id)
    return found


# IGDB's age ratings: the Australian Classification Board is organization 7 (the old "category" 7), and its ratings
# are named "G", "PG", "M", "MA15", "R18" and "RC" (the old "rating" numbers 24 to 29).
_ACB_ORGANIZATION = 7
_ACB_LEGACY_RATINGS = {24: "G", 25: "PG", 26: "M", 27: "MA15", 28: "R18", 29: "RC"}
_ACB_RATINGS = {"G": "G", "PG": "PG", "M": "M", "MA15": "MA15+", "R18": "R18+", "X18": "X18+", "RC": "RC"}


def _acb_rating(age_ratings) -> str:
    """The Australian rating among a game's IGDB age ratings, as written on the classification marks ("MA15+"), or ""."""
    for entry in age_ratings or []:
        if not isinstance(entry, dict):
            continue
        org = entry.get("organization")
        org_id = org.get("id") if isinstance(org, dict) else org
        org_name = str(org.get("name") or "") if isinstance(org, dict) else ""
        if org_id != _ACB_ORGANIZATION and org_name.upper() != "ACB" and entry.get("category") != _ACB_ORGANIZATION:
            continue
        category = entry.get("rating_category")
        name = str(category.get("rating") or "") if isinstance(category, dict) else ""
        if not name:
            name = _ACB_LEGACY_RATINGS.get(entry.get("rating"), "")
        key = re.sub(r"[\s+]", "", name.upper())
        if key in _ACB_RATINGS:
            return _ACB_RATINGS[key]
    return ""


async def lookup_age_rating(title: str, igdb_id: Optional[int] = None) -> Optional[str]:
    """The game's Australian Classification from IGDB ("G", "PG", "M", "MA15+", "R18+" or "RC"), or "" when IGDB has
    none for it (or the game isn't found). None when IGDB isn't set up or couldn't be reached, so the item's page asks
    again on a later visit rather than saving "no rating". The game is the one with this IGDB id, or else the search
    result with the same title."""
    if not title and not igdb_id:
        return ""
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            # Only the current fields are asked for (IGDB rejects a query naming a field it no longer has); the old
            # "category" and "rating" numbers are still understood by _acb_rating should they come back.
            fields = "name,age_ratings.organization.name,age_ratings.rating_category.rating"
            query = f"{where} fields {fields}; limit 8;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            games = res.json() or []
    except Exception:
        return None
    game = (games[0] if games else None) if igdb_id else _pick_match(games, title, "name")
    return _acb_rating(game.get("age_ratings")) if isinstance(game, dict) else ""


# How a game plays: IGDB's game modes, player perspectives and multiplayer modes (the last one per platform, with
# player counts), put into one shape (see play_modes_from_igdb).
_GAME_MODE_KEYS = {
    "single player": "single",
    "multiplayer": "multiplayer",
    "co operative": "coop",
    "split screen": "split_screen",
    "massively multiplayer online mmo": "mmo",
    "battle royale": "battle_royale",
}
_PERSPECTIVE_KEYS = {
    "first person": "first_person",
    "third person": "third_person",
    "bird view isometric": "top_down",
    "side view": "side_view",
    "text": "text",
    "auditory": "auditory",
    "virtual reality": "vr",
}
PLAY_MODE_FLAGS = ("single", "multiplayer", "coop", "split_screen", "lan", "drop_in", "campaign_coop", "mmo",
                   "battle_royale")
PLAY_MODE_COUNTS = ("local_coop", "online_coop", "local_versus", "online_versus")
PLAY_PERSPECTIVES = tuple(_PERSPECTIVE_KEYS.values())
PLAY_MODES_FIELDS = (
    "name,game_modes.name,player_perspectives.name,multiplayer_modes.platform.name,"
    "multiplayer_modes.platform.abbreviation,multiplayer_modes.offlinecoop,multiplayer_modes.offlinecoopmax,"
    "multiplayer_modes.offlinemax,multiplayer_modes.onlinecoop,multiplayer_modes.onlinecoopmax,"
    "multiplayer_modes.onlinemax,multiplayer_modes.splitscreen,multiplayer_modes.splitscreenonline,"
    "multiplayer_modes.lancoop,multiplayer_modes.campaigncoop,multiplayer_modes.dropin"
)
# The collection's platform names that IGDB calls something else (both normalised).
_IGDB_PLATFORM_ALIASES = {
    "pc": "pc microsoft windows",
    "windows": "pc microsoft windows",
    "pc windows": "pc microsoft windows",
    "gamecube": "nintendo gamecube",
    "nes": "nintendo entertainment system",
    "snes": "super nintendo entertainment system",
    "super nintendo": "super nintendo entertainment system",
    "n64": "nintendo 64",
    "genesis": "sega mega drive genesis",
    "mega drive": "sega mega drive genesis",
    "sega genesis": "sega mega drive genesis",
    "sega mega drive": "sega mega drive genesis",
    "xbox series x": "xbox series x s",
    "xbox series s": "xbox series x s",
    "dreamcast": "dreamcast",
    "sega dreamcast": "dreamcast",
    "sega saturn": "sega saturn",
    "ps vita": "playstation vita",
    "psp": "playstation portable",
}


def _platform_matches(ours: str, igdb_platform) -> bool:
    """Whether an IGDB platform ({name, abbreviation}) is the collection's platform with this name."""
    if not ours or not isinstance(igdb_platform, dict):
        return False
    mine = _normalize_platform_name(ours)
    mine = _normalize_platform_name(CONSOLE_ALIASES.get(mine, mine))
    wanted = {mine, _IGDB_PLATFORM_ALIASES.get(mine, mine)}
    name = _normalize_platform_name(igdb_platform.get("name") or "")
    abbr = _normalize_platform_name(igdb_platform.get("abbreviation") or "")
    if name in wanted or (abbr and abbr in wanted):
        return True
    # "Sega Genesis/Mega Drive" and IGDB's "Sega Mega Drive/Genesis": the same words in another order.
    return bool(name) and any(set(name.split()) == set(w.split()) for w in wanted)


def _player_count(value) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return number if number > 1 else 0


def play_modes_from_igdb(game: dict, platform_name: str = "") -> dict:
    """How a game plays, from an IGDB game with PLAY_MODES_FIELDS:
      - flags (PLAY_MODE_FLAGS) set to true when they apply: "single", "coop", "split_screen", "lan", ...;
      - "local_coop", "online_coop", "local_versus", "online_versus": the most players (a number), or true when IGDB
        says so without a number;
      - "perspectives": a list of PLAY_PERSPECTIVES;
      - "platform": the IGDB platform the player counts are for, when one matched this platform name.
    Keys that don't apply are left out, so {} means IGDB knows nothing about how it plays."""
    if not isinstance(game, dict):
        return {}
    found: dict = {}
    for mode in game.get("game_modes") or []:
        key = _GAME_MODE_KEYS.get(_normalize_platform_name(mode.get("name") if isinstance(mode, dict) else ""))
        if key:
            found[key] = True
    perspectives = []
    for view in game.get("player_perspectives") or []:
        key = _PERSPECTIVE_KEYS.get(_normalize_platform_name(view.get("name") if isinstance(view, dict) else ""))
        if key and key not in perspectives:
            perspectives.append(key)
    if perspectives:
        found["perspectives"] = perspectives

    # The multiplayer details are per platform: this platform's when IGDB has them, else every platform's together.
    modes = [m for m in game.get("multiplayer_modes") or [] if isinstance(m, dict)]
    mine = [m for m in modes if _platform_matches(platform_name, m.get("platform"))] if platform_name else []
    if mine:
        found["platform"] = str((mine[0].get("platform") or {}).get("name") or "")
    for mode in mine or modes:
        for key, on, count in (
            ("local_coop", mode.get("offlinecoop"), mode.get("offlinecoopmax")),
            ("online_coop", mode.get("onlinecoop"), mode.get("onlinecoopmax")),
            ("local_versus", None, mode.get("offlinemax")),
            ("online_versus", None, mode.get("onlinemax")),
        ):
            players = _player_count(count)
            if not (on or players):
                continue
            current = found.get(key)
            best = max(players, current if isinstance(current, int) and not isinstance(current, bool) else 0)
            found[key] = best or True
        if mode.get("splitscreen") or mode.get("splitscreenonline"):
            found["split_screen"] = True
        if mode.get("lancoop"):
            found["lan"] = True
        if mode.get("dropin"):
            found["drop_in"] = True
        if mode.get("campaigncoop"):
            found["campaign_coop"] = True
    if any(k in found for k in ("local_coop", "online_coop")):
        found["coop"] = True
    if any(k in found for k in ("local_versus", "online_versus")):
        found["multiplayer"] = True
    if not found.get("platform"):
        found.pop("platform", None)
    return found


def clean_play_modes(value) -> dict:
    """Play modes as saved: only the known keys, each with a value of the right kind (see play_modes_from_igdb)."""
    if not isinstance(value, dict):
        return {}
    clean: dict = {}
    for key in PLAY_MODE_FLAGS:
        if value.get(key) is True:
            clean[key] = True
    for key in PLAY_MODE_COUNTS:
        raw = value.get(key)
        if raw is True:
            clean[key] = True
        elif not isinstance(raw, bool):
            players = _player_count(raw)
            if players:
                clean[key] = min(players, 999)
    perspectives = [p for p in value.get("perspectives") or [] if p in PLAY_PERSPECTIVES]
    if perspectives:
        clean["perspectives"] = list(dict.fromkeys(perspectives))
    for key in ("platform",):
        if isinstance(value.get(key), str) and value[key].strip():
            clean[key] = value[key].strip()[:100]
    if isinstance(value.get("igdb_id"), int) and not isinstance(value.get("igdb_id"), bool):
        clean["igdb_id"] = value["igdb_id"]
    if value.get("edited") is True:
        clean["edited"] = True
    return clean


async def lookup_play_modes(title: str, igdb_id: Optional[int] = None, platform_name: str = "") -> Optional[dict]:
    """How the game plays (see play_modes_from_igdb), plus "igdb_id" (the game it's for). {} when IGDB has nothing
    or the game isn't found; None when IGDB isn't set up or couldn't be reached, so the page asks again later. The
    game is the one with this IGDB id, or else the search result with the same title."""
    if not title and not igdb_id:
        return {}
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            query = f"{where} fields {PLAY_MODES_FIELDS}; limit 8;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            games = res.json() or []
    except Exception:
        return None
    game = (games[0] if games else None) if igdb_id else _pick_match(games, title, "name")
    if not isinstance(game, dict):
        return {}
    found = play_modes_from_igdb(game, platform_name)
    if found and game.get("id"):
        found["igdb_id"] = int(game["id"])
    return found


async def lookup_play_mode_games(igdb_ids) -> Optional[dict]:
    """IGDB's games with these ids, with PLAY_MODES_FIELDS, for play_modes_from_igdb: {igdb_id: game}. An id IGDB
    doesn't know is left out. None when IGDB isn't set up or couldn't be reached."""
    ids = sorted({int(i) for i in igdb_ids if i})
    if not ids:
        return {}
    rows: list = []
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            for start in range(0, len(ids), 200):
                batch = ids[start:start + 200]
                query = f"where id = ({','.join(map(str, batch))}); fields {PLAY_MODES_FIELDS}; limit {len(batch)};"
                res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
                if res.status_code >= 400:
                    return None
                rows.extend(res.json() or [])
                await asyncio.sleep(0.3)  # IGDB allows four requests a second
    except Exception:
        return None
    return {int(g["id"]): g for g in rows if isinstance(g, dict) and g.get("id")}


async def _igdb_overview(title: str, igdb_id: Optional[int]) -> Optional[str]:
    """IGDB's summary of the game (its storyline when it has no summary), or "" when it has neither or the game isn't
    found. None when IGDB isn't set up or couldn't be reached."""
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return None
            where = f"where id = {int(igdb_id)};" if igdb_id else f'search "{_igdb_query_text(title)}";'
            query = f"{where} fields name,summary,storyline; limit 8;"
            res = await client.post("https://api.igdb.com/v4/games", headers=headers, content=query)
            if res.status_code >= 400:
                return None
            games = res.json() or []
    except Exception:
        return None
    game = (games[0] if games else None) if igdb_id else _pick_match(games, title, "name")
    if not isinstance(game, dict):
        return ""
    return str(game.get("summary") or game.get("storyline") or "").strip()


async def _rawg_overview(title: str) -> Optional[str]:
    """RAWG's description of the game with this title, or "" when it has none or the game isn't found. None when RAWG
    isn't set up or couldn't be reached."""
    if not title:
        return ""
    found = await lookup_rawg_title(title)
    if found.get("error"):
        return None
    match = _pick_match(found.get("results") or [], title, "title")
    if not match or not match.get("rawg_id"):
        return ""
    details = await lookup_rawg_details(match["rawg_id"])
    if details.get("error"):
        return None
    return str(details.get("description") or "").strip()


async def lookup_overview(title: str, igdb_id: Optional[int] = None) -> Optional[str]:
    """The game's overview: IGDB's summary, else RAWG's description. "" when neither has one for it, so the item's
    page can save that and not search again; None when neither could be asked (not set up, or not reachable), so the
    page tries again on a later visit."""
    if not title and not igdb_id:
        return ""
    igdb = await _igdb_overview(title, igdb_id)
    if igdb:
        return igdb
    rawg = await _rawg_overview(title)
    if rawg:
        return rawg
    return None if igdb is None and rawg is None else ""


# Home's trending games change through the day, not by the minute: each answer is kept for an hour.
_TRENDING_TTL = 60 * 60
_trending_cache: dict = {"expires_at": 0.0, "result": None}
_TRENDING_LIMIT = 24
# IGDB's own popularity measures (popularity_primitives.popularity_type): visits to a game's IGDB page, and people
# marking it as being played now.
_POPULARITY_VISITS = 1
_POPULARITY_PLAYING = 3
_TRENDING_GAME_FIELDS = (
    "name,first_release_date,summary,total_rating,hypes,cover.image_id,artworks.image_id,screenshots.image_id,"
    "platforms.abbreviation,platforms.name,genres.name,parent_game,version_parent"
)
# Home's rows, top to bottom: (key, title).
_TRENDING_RAILS = (
    ("trending", "Trending now"),
    ("playing", "Being played right now"),
    ("new", "New releases"),
    ("upcoming", "Most anticipated"),
)


def _igdb_image(image_id: Optional[str], size: str) -> Optional[str]:
    return f"https://images.igdb.com/igdb/image/upload/{size}/{image_id}.jpg" if image_id else None


def _trending_game(game: dict, need_cover: bool = True) -> Optional[dict]:
    """One IGDB game as Home shows it, or None for one that can't be shown (no name or cover, or an edition or DLC of
    another game). need_cover=False keeps a game with no cover (its cover_url is then None)."""
    if not isinstance(game, dict) or not game.get("id") or not game.get("name"):
        return None
    if game.get("parent_game") or game.get("version_parent"):
        return None
    cover = (game.get("cover") or {}).get("image_id")
    if not cover and need_cover:
        return None
    pictures = (game.get("artworks") or []) + (game.get("screenshots") or [])
    art = next((p.get("image_id") for p in pictures if isinstance(p, dict) and p.get("image_id")), None)
    platforms = []
    for platform in game.get("platforms") or []:
        label = (platform.get("abbreviation") or platform.get("name")) if isinstance(platform, dict) else None
        if label and label not in platforms:
            platforms.append(label)
    rating = _score(game.get("total_rating"))
    return {
        "igdb_id": int(game["id"]),
        "title": game["name"],
        "release_date": _to_iso_date(game.get("first_release_date")),
        "summary": game.get("summary") or "",
        "cover_url": _igdb_image(cover, "t_cover_big"),
        "backdrop_url": _igdb_image(art, "t_1080p"),
        "platforms": platforms,
        "genres": [g.get("name") for g in game.get("genres") or [] if isinstance(g, dict) and g.get("name")],
        "rating": round(rating) if rating else None,
    }


def _trending_rail(games: list, limit: int = _TRENDING_LIMIT) -> list:
    """The games of one of Home's rows, each once and in order, leaving out those that can't be shown."""
    shown = []
    seen = set()
    for game in games or []:
        entry = _trending_game(game)
        if entry and entry["igdb_id"] not in seen:
            seen.add(entry["igdb_id"])
            shown.append(entry)
        if len(shown) >= limit:
            break
    return shown


async def lookup_trending_games() -> dict:
    """Home's rows of games from IGDB: trending (most visited on IGDB), being played right now, new releases (out in the
    last six weeks, most hyped first) and most anticipated (not out yet, most hyped first).

    Returns {"rails": [{"key", "title", "games": see _trending_game}], "error": None, or why nothing could be looked
    up}. Two IGDB requests (multiquery); a full answer is kept for an hour."""
    if not _env_any("IGDB_CLIENT_ID") or not _env_any("IGDB_CLIENT_SECRET"):
        return {"rails": [], "error": "igdb_not_configured"}
    cached = _trending_cache.get("result")
    if cached and _trending_cache.get("expires_at", 0) > time.time():
        return cached

    now = int(time.time())
    main_game = "parent_game = null & version_parent = null & cover != null"
    want = _TRENDING_LIMIT * 2  # more than are shown: some turn out to be editions or have no cover
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return {"rails": [], "error": "igdb_token"}

            first = "\n".join([
                f'query popularity_primitives "trending" {{ fields game_id,value; '
                f"where popularity_type = {_POPULARITY_VISITS}; sort value desc; limit {want}; }};",
                f'query popularity_primitives "playing" {{ fields game_id,value; '
                f"where popularity_type = {_POPULARITY_PLAYING}; sort value desc; limit {want}; }};",
                f'query games "new" {{ fields {_TRENDING_GAME_FIELDS}; '
                f"where {main_game} & first_release_date >= {now - 42 * 86400} & first_release_date <= {now} "
                f"& hypes > 0; sort hypes desc; limit {want}; }};",
                f'query games "upcoming" {{ fields {_TRENDING_GAME_FIELDS}; '
                f"where {main_game} & first_release_date > {now}; sort hypes desc; limit {want}; }};",
            ])
            res = await client.post("https://api.igdb.com/v4/multiquery", headers=headers, content=first)
            if res.status_code >= 400:
                return {"rails": [], "error": f"igdb_status_{res.status_code}"}
            found = {
                part.get("name"): part.get("result") or []
                for part in res.json() or []
                if isinstance(part, dict)
            }

            # The popularity lists only name the games: look those up, then keep each list's order.
            ranked = {
                key: [int(p["game_id"]) for p in found.get(key, []) if isinstance(p, dict) and p.get("game_id")]
                for key in ("trending", "playing")
            }
            ids = sorted({i for key in ranked for i in ranked[key]})
            by_id: dict = {}
            if ids:
                await asyncio.sleep(0.3)  # IGDB allows four requests a second
                res = await client.post(
                    "https://api.igdb.com/v4/games",
                    headers=headers,
                    content=f"fields {_TRENDING_GAME_FIELDS}; where id = ({','.join(map(str, ids))}); limit 500;",
                )
                if res.status_code < 400:
                    for game in res.json() or []:
                        if isinstance(game, dict) and game.get("id"):
                            by_id[int(game["id"])] = game
    except Exception:
        return {"rails": [], "error": "igdb_failed"}

    games_for = {
        "trending": [by_id[i] for i in ranked["trending"] if i in by_id],
        "playing": [by_id[i] for i in ranked["playing"] if i in by_id],
        "new": found.get("new", []),
        "upcoming": found.get("upcoming", []),
    }
    rails = [{"key": key, "title": title, "games": _trending_rail(games_for[key])} for key, title in _TRENDING_RAILS]
    rails = [rail for rail in rails if rail["games"]]
    result = {"rails": rails, "error": None if rails else "nothing_found"}
    if len(rails) == len(_TRENDING_RAILS):
        _trending_cache.update(expires_at=time.time() + _TRENDING_TTL, result=result)
    return result


# The Search page's IGDB answers, kept for a few minutes so Back to a search (or typing the same words again) is
# instant and doesn't spend IGDB's four-a-second allowance.
_SEARCH_TTL = 10 * 60
_SEARCH_CACHE_SIZE = 200
_SEARCH_LIMIT = 40
_search_cache: dict = {}


async def lookup_search_games(query: str) -> dict:
    """Games on IGDB matching the words typed on the Search page, best match first: each main game once (no editions or
    DLC), with or without a cover.

    Returns {"games": [see _trending_game], "error": None, or why nothing could be looked up}."""
    text = _igdb_query_text(query)[:100]
    if not text:
        return {"games": [], "error": None}
    if not _env_any("IGDB_CLIENT_ID") or not _env_any("IGDB_CLIENT_SECRET"):
        return {"games": [], "error": "igdb_not_configured"}
    key = text.lower()
    cached = _search_cache.get(key)
    if cached and cached[0] > time.time():
        return cached[1]

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return {"games": [], "error": "igdb_token"}
            res = await client.post(
                "https://api.igdb.com/v4/games",
                headers=headers,
                content=(
                    f'search "{text}"; fields {_TRENDING_GAME_FIELDS}; '
                    f"where parent_game = null & version_parent = null; limit {_SEARCH_LIMIT};"
                ),
            )
            if res.status_code >= 400:
                return {"games": [], "error": f"igdb_status_{res.status_code}"}
            rows = res.json() or []
    except Exception:
        return {"games": [], "error": "igdb_failed"}

    games = []
    seen = set()
    for row in rows if isinstance(rows, list) else []:
        entry = _trending_game(row, need_cover=False)
        if entry and entry["igdb_id"] not in seen:
            seen.add(entry["igdb_id"])
            games.append(entry)
    result = {"games": games, "error": None}
    if len(_search_cache) >= _SEARCH_CACHE_SIZE:
        _search_cache.pop(next(iter(_search_cache)))  # the oldest search
    _search_cache[key] = (time.time() + _SEARCH_TTL, result)
    return result


# A game's own page for one not in the collection (opened from Search or Home): everything shown there, in one IGDB
# request, plus its players' times to beat. The developer/publisher flags say which company is which.
_GAME_PAGE_FIELDS = (
    "name,first_release_date,summary,storyline,total_rating,total_rating_count,url,cover.image_id,"
    "artworks.image_id,screenshots.image_id,platforms.name,platforms.abbreviation,genres.name,themes.name,"
    "game_modes.name,involved_companies.company.name,involved_companies.developer,involved_companies.publisher,"
    "videos.name,videos.video_id,age_ratings.organization.name,age_ratings.rating_category.rating,"
    "similar_games.name,similar_games.cover.image_id,similar_games.first_release_date,"
    + ",".join(f for f in PLAY_MODES_FIELDS.split(",") if f not in ("name", "game_modes.name"))
)
_GAME_PAGE_TTL = 60 * 60
_GAME_PAGE_CACHE_SIZE = 100
_GAME_PAGE_SCREENSHOTS = 12
_GAME_PAGE_SIMILAR = 12
_game_page_cache: dict = {}


def _game_page(game: dict, times: dict) -> dict:
    """One IGDB game as its page shows it."""
    companies = game.get("involved_companies") or []

    def company(role: str) -> Optional[str]:
        return next(
            (c["company"]["name"] for c in companies if c.get(role) and (c.get("company") or {}).get("name")), None
        )

    def names(key: str) -> list:
        return [x.get("name") for x in game.get(key) or [] if isinstance(x, dict) and x.get("name")]

    platforms = []
    for platform in game.get("platforms") or []:
        name = str(platform.get("name") or "").strip() if isinstance(platform, dict) else ""
        if name:
            platforms.append({"name": name, "abbr": str(platform.get("abbreviation") or name).strip()})

    artworks = [a.get("image_id") for a in game.get("artworks") or [] if isinstance(a, dict) and a.get("image_id")]
    shots = [a.get("image_id") for a in game.get("screenshots") or [] if isinstance(a, dict) and a.get("image_id")]
    backdrop = next(iter(artworks + shots), None)

    videos = [v for v in game.get("videos") or [] if isinstance(v, dict) and v.get("video_id")]
    trailer = min(videos, key=lambda v: _trailer_rank(v.get("name")))["video_id"] if videos else None

    similar = []
    for other in game.get("similar_games") or []:
        if not isinstance(other, dict) or not other.get("id") or not other.get("name"):
            continue
        similar.append({
            "igdb_id": int(other["id"]),
            "title": other["name"],
            "release_date": _to_iso_date(other.get("first_release_date")),
            "cover_url": _igdb_image((other.get("cover") or {}).get("image_id"), "t_cover_big"),
        })

    rating = _score(game.get("total_rating"))
    return {
        "igdb_id": int(game["id"]),
        "title": game.get("name"),
        "release_date": _to_iso_date(game.get("first_release_date")),
        "summary": game.get("summary") or "",
        "storyline": game.get("storyline") or "",
        "rating": round(rating) if rating else None,
        "rating_count": int(game.get("total_rating_count") or 0) or None,
        "cover_url": _igdb_image((game.get("cover") or {}).get("image_id"), "t_cover_big"),
        "backdrop_url": _igdb_image(backdrop, "t_1080p"),
        "screenshots": [
            {"thumb": _igdb_image(i, "t_screenshot_big"), "full": _igdb_image(i, "t_1080p")}
            for i in shots[:_GAME_PAGE_SCREENSHOTS]
        ],
        "platforms": platforms,
        "genres": names("genres"),
        "themes": names("themes"),
        "modes": names("game_modes"),
        "developer": company("developer"),
        "publisher": company("publisher"),
        "trailer_key": trailer,
        "age_rating": _acb_rating(game.get("age_ratings")),
        "time_to_beat": times,
        # Every platform's multiplayer details together: the page is for the game, not one platform's copy.
        "play_modes": play_modes_from_igdb(game),
        "similar": similar[:_GAME_PAGE_SIMILAR],
        "igdb_url": game.get("url") or None,
    }


async def lookup_game_page(igdb_id: int) -> dict:
    """Everything a game's page shows for a game not in the collection, from IGDB by its id.

    Returns {"game": see _game_page, or None, "error": None, or why it couldn't be looked up ("igdb_not_configured",
    "not_found", ...)}. A found game is kept for an hour."""
    igdb_id = int(igdb_id)
    if not _env_any("IGDB_CLIENT_ID") or not _env_any("IGDB_CLIENT_SECRET"):
        return {"game": None, "error": "igdb_not_configured"}
    cached = _game_page_cache.get(igdb_id)
    if cached and cached[0] > time.time():
        return cached[1]

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return {"game": None, "error": "igdb_token"}
            game_res, times_res = await asyncio.gather(
                client.post(
                    "https://api.igdb.com/v4/games",
                    headers=headers,
                    content=f"where id = {igdb_id}; fields {_GAME_PAGE_FIELDS}; limit 1;",
                ),
                client.post(
                    "https://api.igdb.com/v4/game_time_to_beats",
                    headers=headers,
                    content=f"where game_id = {igdb_id}; fields hastily,normally,completely,count; limit 1;",
                ),
            )
            if game_res.status_code >= 400:
                return {"game": None, "error": f"igdb_status_{game_res.status_code}"}
            rows = game_res.json() or []
            time_rows = (times_res.json() or []) if times_res.status_code < 400 else []
    except Exception:
        return {"game": None, "error": "igdb_failed"}

    game = rows[0] if isinstance(rows, list) and rows and isinstance(rows[0], dict) else None
    if not game or not game.get("id") or not game.get("name"):
        return {"game": None, "error": "not_found"}

    # Times to beat, in hours, as lookup_time_to_beat gives them (without the id: it is the page's own).
    row = time_rows[0] if isinstance(time_rows, list) and time_rows and isinstance(time_rows[0], dict) else {}
    times = {
        "main": _hours(row.get("hastily")),
        "extra": _hours(row.get("normally")),
        "complete": _hours(row.get("completely")),
    }
    times = {k: v for k, v in times.items() if v}
    if times and row.get("count"):
        times["count"] = int(row["count"])

    result = {"game": _game_page(game, times), "error": None}
    if len(_game_page_cache) >= _GAME_PAGE_CACHE_SIZE:
        _game_page_cache.pop(next(iter(_game_page_cache)))  # the oldest
    _game_page_cache[igdb_id] = (time.time() + _GAME_PAGE_TTL, result)
    return result


async def lookup_item_extras(title: str, igdb_id: Optional[int] = None) -> dict:
    """The screenshots and similar games shown at the bottom of an item's page, from the game's IGDB page (see
    lookup_game_page, so they're kept for an hour too). The game is the one with this IGDB id, or else the search result
    with the same title.

    Returns {"igdb_id", "screenshots", "similar", "error"}: lists that are empty when there's nothing to show, with the
    reason in "error" ("igdb_not_configured", "not_found", ...)."""
    empty = {"igdb_id": None, "screenshots": [], "similar": []}
    if not igdb_id:
        found = await lookup_igdb_title(title) if str(title or "").strip() else {"results": [], "error": "not_found"}
        match = _pick_match(found.get("results") or [], title, "title")
        if not match or not match.get("igdb_id"):
            return {**empty, "error": found.get("error") or "not_found"}
        igdb_id = match["igdb_id"]
    page = await lookup_game_page(int(igdb_id))
    game = page.get("game")
    if not game:
        return {**empty, "error": page.get("error") or "not_found"}
    return {"igdb_id": game["igdb_id"], "screenshots": game["screenshots"], "similar": game["similar"], "error": None}


_OPENCRITIC_HOST = "opencritic-api.p.rapidapi.com"
# Outlets whose own review score is shown on the item page: our key -> the outlet's name on OpenCritic.
_OPENCRITIC_OUTLETS = {"ign": "IGN", "gamespot": "GameSpot"}
# Reviews come 10 to a page, most-read outlets first; IGN and GameSpot are nearly always on the first page or two.
_OPENCRITIC_REVIEW_PAGES = 5


class _OpenCriticUnavailable(Exception):
    """OpenCritic refused or failed (for example the free plan's daily limit was reached): worth trying again later."""


def _review_score(review: dict) -> Optional[dict]:
    """An outlet's own score for a review, on its own scale ({"score": 9, "out_of": 10}), or None.

    The score is read against the review's score format (its `base` is the top of the scale, e.g. 10). A score above
    that is taken to be out of 100 and scaled down; without a usable scale, OpenCritic's 0-100 version is used."""
    score = _score(review.get("score"))
    if not score:
        return None
    base = _score((review.get("ScoreFormat") or {}).get("base"))
    if base and base < score <= 100:
        score = round(score * base / 100, 1)
    if not base or score > base:
        score, base = _score(review.get("npScore")) or score, 100
    found = {"score": score, "out_of": base}
    if review.get("externalUrl"):
        found["url"] = review["externalUrl"]
    return found


async def _opencritic_scores(title: str) -> dict:
    """OpenCritic's Top Critic Average (out of 100) and IGN's and GameSpot's own scores, through OpenCritic's API on
    RapidAPI. Needs a RapidAPI key with the OpenCritic API subscribed (Settings, or OPENCRITIC_API_KEY).

    Costs one search and two to six requests per game. When OpenCritic can't be reached or the daily limit is used up,
    {"retry": True} is returned so the item's page looks again on a later visit rather than saving "no scores"."""
    key = _env_any("OPENCRITIC_API_KEY", "RAPIDAPI_KEY")
    if not key or not title:
        return {}
    headers = {"X-RapidAPI-Key": key, "X-RapidAPI-Host": _OPENCRITIC_HOST, "User-Agent": "Pixelated/1.0"}
    try:
        async with httpx.AsyncClient(timeout=12, headers=headers, base_url=f"https://{_OPENCRITIC_HOST}") as client:

            async def get(path: str, **params):
                res = await client.get(path, params=params or None)
                if res.status_code == 404:
                    return None
                if res.status_code >= 400:
                    raise _OpenCriticUnavailable(res.status_code)
                return res.json() if res.content else None

            results = await get("/game/search", criteria=title) or []
            # The same title, or failing that a near-perfect trigram match (OpenCritic's `dist`: 0 is exact).
            match = _pick_match(results, title, "name") or next(
                (r for r in results if isinstance(r.get("dist"), (int, float)) and r["dist"] <= 0.1), None
            )
            if not match or not match.get("id"):
                return {}
            game_id = int(match["id"])
            game = await get(f"/game/{game_id}") or {}

            found = {}
            top = _score(game.get("topCriticScore"))
            if top:
                found["opencritic"] = round(top)
                if game.get("tier"):
                    found["opencritic_tier"] = game["tier"]
                if game.get("url"):
                    found["opencritic_url"] = game["url"]

            wanted = {name.lower(): field for field, name in _OPENCRITIC_OUTLETS.items()}
            if game.get("numReviews"):
                for page in range(_OPENCRITIC_REVIEW_PAGES):
                    reviews = await get(f"/review/game/{game_id}", sort="popularity", skip=page * 10) or []
                    for review in reviews:
                        outlet = str((review.get("Outlet") or {}).get("name") or "").strip().lower()
                        if outlet in wanted:
                            score = _review_score(review)
                            if score:
                                found[wanted.pop(outlet)] = score
                    if not wanted or len(reviews) < 10:
                        break
            return found
    except Exception:
        return {"retry": True}


# Metacritic has no API, but each game's page (www.metacritic.com/game/<slug>/) carries its Metascore in a schema.org
# block, which is read here. Its search page is drawn by the browser, so the page is found from the title instead.
_METACRITIC_LD = re.compile(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
_EDITION_SUFFIX = re.compile(
    r"\s*[-–:]?\s*\b(?:gold|deluxe|digital deluxe|ultimate|standard|special|collector'?s|complete|definitive|limited|"
    r"premium|launch|day one|anniversary|game of the year|goty)\s+edition\s*$",
    re.I,
)
_BRACKETED_SUFFIX = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]\s*$")


def _metacritic_slug(title: str) -> str:
    """Metacritic's address for a title: "Marvel's Wolverine" is marvels-wolverine, "Pokémon" is pokemon."""
    text = unicodedata.normalize("NFKD", str(title or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"['’`]", "", text)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def _metacritic_slugs(title: str) -> list:
    """The addresses to try for a title: as it is, then without a trailing "(PS5)" or "[Import]", then without an
    edition ("Gold Edition", "Game of the Year Edition"), as editions share the game's page."""
    plain = _BRACKETED_SUFFIX.sub("", str(title or "")).strip()
    slugs = []
    for candidate in (title, plain, _EDITION_SUFFIX.sub("", plain).strip()):
        slug = _metacritic_slug(candidate)
        if slug and slug not in slugs:
            slugs.append(slug)
    return slugs


def _metacritic_from_page(html: str) -> Optional[dict]:
    """The game's name, Metascore and review count from a Metacritic game page, or None if it isn't one. The score is
    None when the game has no Metascore yet (unreleased, or too few reviews)."""
    for block in _METACRITIC_LD.findall(html or ""):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for item in data if isinstance(data, list) else [data]:
            if not isinstance(item, dict) or item.get("@type") != "VideoGame":
                continue
            rating = item.get("aggregateRating") or {}
            return {
                "name": item.get("name") or "",
                "score": _score(rating.get("ratingValue")),
                "count": rating.get("reviewCount") or None,
            }
    return None


async def _metacritic_scores(title: str) -> dict:
    """The Metascore (out of 100) from Metacritic itself, with a link to its page.

    {"metacritic_checked": True} is added once Metacritic has answered, found or not, so the background fill doesn't
    ask again for the same game; when Metacritic can't be reached it's left out, so it's asked again later."""
    if not title:
        return {}
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Pixelated/1.0"}) as client:
            for slug in _metacritic_slugs(title):
                url = f"https://www.metacritic.com/game/{slug}/"
                res = await client.get(url)
                if res.status_code == 404:
                    continue
                if res.status_code >= 400:
                    return {}
                page = _metacritic_from_page(res.text)
                if not page:
                    continue
                if not page["score"]:
                    return {"metacritic_checked": True}
                found = {"metacritic": page["score"], "metacritic_url": url, "metacritic_checked": True}
                if page["count"]:
                    found["metacritic_count"] = page["count"]
                return found
    except Exception:
        return {}
    return {"metacritic_checked": True}


async def lookup_scores(title: str, igdb_id: Optional[int] = None, opencritic: bool = True) -> dict:
    """Review scores for a game from IGDB, RAWG, Metacritic and OpenCritic (whichever are set up); an empty dict when
    none are found. Includes "retry": True when OpenCritic couldn't be asked this time.

    Metacritic's own Metascore wins over RAWG's copy of it, which is missing for most recent games. `opencritic`:
    False leaves OpenCritic out (the background fill, so as not to use up its daily limit) and marks the scores
    "retry" when it's set up, so the item's page asks it on the next visit."""
    if not title and not igdb_id:
        return {}
    igdb, rawg, metacritic, critic = await asyncio.gather(
        _igdb_scores(title, igdb_id),
        _rawg_scores(title),
        _metacritic_scores(title),
        _opencritic_scores(title) if opencritic else _nothing(),
    )
    if not opencritic and _env_any("OPENCRITIC_API_KEY", "RAPIDAPI_KEY"):
        critic = {"retry": True}
    return {**igdb, **rawg, **metacritic, **critic}


async def _nothing() -> dict:
    return {}


# IGN's game guides are wikis at www.ign.com/wikis/<slug>, where the slug is the title written the way Metacritic
# writes it ("Marvel's Spider-Man" is marvels-spider-man). Each page carries the guide's contents in its Next.js data,
# and the walkthrough is one of its sections, with a page per chapter (some, like Red Dead Redemption 2's, with a page
# per mission under each chapter).
_IGN_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)
_IGN_MAX_CHAPTERS = 80
_IGN_MAX_PARTS = 60


def _ign_link(wiki_slug: str, path: str) -> str:
    """The address of a page in an IGN wiki; `path` is as IGN gives it ("Kingdom%27s_Edge"), already escaped."""
    return f"https://www.ign.com/wikis/{wiki_slug}/{path}"


def _ign_walkthrough_section(navigation: list) -> Optional[dict]:
    """The walkthrough among a guide's sections: one called "Walkthrough" (or "Walkthrough and Mission List", "Main
    Story Walkthrough") before any other with the word in it, such as a DLC's. Only one with chapters under it."""
    sections = [
        node for node in navigation or []
        if isinstance(node, dict) and node.get("subnav") and re.search(r"walkthrough", str(node.get("label") or ""), re.I)
    ]
    main = re.compile(r"^\s*(?:main\s+)?(?:story\s+)?walkthrough\b", re.I)
    return next((node for node in sections if main.search(str(node.get("label") or ""))), None) or (
        sections[0] if sections else None
    )


def _ign_walkthrough_from_page(html_text: str) -> Optional[dict]:
    """A guide's walkthrough from one of its IGN wiki pages: {"title": the game, as IGN names it, "url": the walkthrough
    page, "chapters": [{"title", "url", "parts": [{"title", "url"}, ...]}, ...]} in the guide's order. An empty dict
    when the guide has no walkthrough, and None when the page isn't an IGN wiki page."""
    match = _IGN_NEXT_DATA.search(html_text or "")
    if not match:
        return None
    try:
        page = ((json.loads(match.group(1)).get("props") or {}).get("pageProps") or {}).get("page") or {}
    except ValueError:
        return None
    wiki_slug = page.get("wikiSlug") or page.get("slug")
    if not isinstance(page.get("navigation"), list) or not wiki_slug:
        return None
    section = _ign_walkthrough_section(page["navigation"])
    if not section:
        return {}

    def entries(nodes: list, limit: int) -> list:
        found = []
        for node in nodes or []:
            label = html.unescape(str(node.get("label") or "")).strip() if isinstance(node, dict) else ""
            path = str(node.get("url") or "").strip() if isinstance(node, dict) else ""
            if label and path:
                found.append({"title": label, "url": _ign_link(wiki_slug, path), "subnav": node.get("subnav")})
            if len(found) >= limit:
                break
        return found

    chapters = []
    for chapter in entries(section["subnav"], _IGN_MAX_CHAPTERS):
        parts = entries(chapter.pop("subnav"), _IGN_MAX_PARTS)
        chapter["parts"] = [{"title": part["title"], "url": part["url"]} for part in parts]
        chapters.append(chapter)
    if not chapters:
        return {}
    url = _ign_link(wiki_slug, section["url"]) if section.get("url") else _ign_link(wiki_slug, "")
    return {"title": html.unescape(str(page.get("name") or "")).strip(), "url": url, "chapters": chapters}


_IGN_WIKI_LINK = re.compile(r"ign\.com/wikis/([a-z0-9]+(?:-[a-z0-9]+)*)", re.I)
_IGN_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# What a remake, remaster or new release adds to a name. IGN often keeps the guide under the original's name, or that
# name with "3D" or "HD" (Ocarina of Time's is the-legend-of-zelda-ocarina-of-time-3d).
_REMAKE_SUFFIX = re.compile(
    r"\s*[-–:]?\s*\b(?:remake|remastered|remaster|hd remaster|hd|reloaded|reforged|reimagined|director'?s cut|"
    r"(?:nintendo\s+)?switch\s+2\s+edition|the\s+complete\s+edition|complete\s+edition)\s*$",
    re.I,
)
_IGN_VARIANT_SUFFIXES = ("", "3d", "hd", "remastered", "remake")
_IGN_MAX_TRIES = 30
# A brand in front of the name, which IGN often leaves out of a guide's address: "Marvel's Spider-Man: Miles Morales"
# is at spider-man-miles-morales (which IGN sends on to spider-man-ps5-miles-morales).
_BRAND_PREFIX = re.compile(
    r"^\s*(?:marvel|tom\s+clancy|sid\s+meier|disney(?:\s*[•·&]?\s*pixar)?|clive\s+barker|american\s+mcgee|"
    r"james\s+cameron|peter\s+jackson|tim\s+burton|hideo\s+kojima|stan\s+lee)['’]s\s+(?=\S)",
    re.I,
)


def _without_brand(title: str) -> str:
    """The title without a brand in front ("Marvel's", "Tom Clancy's"); "" when it has none."""
    shorter = _BRAND_PREFIX.sub("", str(title or ""), count=1).strip()
    return shorter if shorter != str(title or "").strip() else ""


def ign_wiki_slug(text: str) -> Optional[str]:
    """The wiki's slug from an IGN guide link ("https://www.ign.com/wikis/elden-ring/Walkthrough" is elden-ring), or
    from a slug itself; None for anything else."""
    text = str(text or "").strip()
    match = _IGN_WIKI_LINK.search(text)
    if match:
        return match.group(1).lower()
    return text.lower() if _IGN_SLUG.match(text) and "-" in text else None


def _ign_name_slugs(names: list) -> list:
    """IGN-style addresses for a game known by these names, most likely first: each name as it is, then without an
    edition or "Remake"/"Remastered"/"HD", then without a brand in front ("Marvel's"), then the part after a colon (IGN
    files "The Legend of Zelda: Ocarina of Time Remake" under ocarina-of-time-remake)."""

    def shortened(text: str) -> str:
        for _ in range(3):
            shorter = _REMAKE_SUFFIX.sub("", _EDITION_SUFFIX.sub("", text)).strip()
            if shorter == text:
                break
            text = shorter
        return text

    bases = []
    for name in names:
        plain = _BRACKETED_SUFFIX.sub("", str(name or "")).strip()
        subtitle = plain.split(":", 1)[1].strip() if ":" in plain else ""
        if len(subtitle.split()) < 2:
            subtitle = ""
        unbranded = _without_brand(plain)
        for candidate in (
            name,
            plain,
            shortened(plain),
            unbranded,
            shortened(unbranded) if unbranded else "",
            subtitle,
            shortened(subtitle) if subtitle else "",
        ):
            slug = _metacritic_slug(candidate)
            if slug and slug not in bases:
                bases.append(slug)
    return bases


def _ign_candidate_slugs(names: list) -> list:
    """The IGN wiki addresses to try for a game known by these names: those of _ign_name_slugs, then each of them with
    "3d", "hd", "remastered" or "remake" on the end. At most _IGN_MAX_TRIES."""
    slugs = []
    bases = _ign_name_slugs(names)
    for suffix in _IGN_VARIANT_SUFFIXES:
        for base in bases:
            if suffix and (base.endswith(f"-{suffix}") or base == suffix):
                continue
            slug = f"{base}-{suffix}" if suffix else base
            if slug not in slugs:
                slugs.append(slug)
    return slugs[:_IGN_MAX_TRIES]


async def _ign_guide(client: httpx.AsyncClient, slug: str):
    """One IGN wiki's walkthrough: (walkthrough, failed). The walkthrough is as _ign_walkthrough_from_page gives it, or
    None when there's no such wiki; `failed` is True when IGN couldn't be reached or answered with an error."""
    try:
        res = await client.get(f"https://www.ign.com/wikis/{slug}")
    except Exception:
        return None, True
    if res.status_code == 404:
        return None, False
    if res.status_code >= 400:
        return None, True
    return _ign_walkthrough_from_page(res.text), False


_IGN_GAME_LINK = re.compile(r"ign\.com/games/([a-z0-9]+(?:-[a-z0-9]+)*)", re.I)
_IGN_GAME_PAGES_TRIED = 8


def _ign_game_page_wiki(html_text: str) -> Optional[str]:
    """The guide IGN links to from one of its game pages (www.ign.com/games/<slug>): its wiki's slug, or None when
    the game has no guide or the page isn't a game page."""
    match = _IGN_NEXT_DATA.search(html_text or "")
    if not match:
        return None
    try:
        page = ((json.loads(match.group(1)).get("props") or {}).get("pageProps") or {}).get("page") or {}
    except ValueError:
        return None
    return ign_wiki_slug(str(page.get("wikiSlug") or "")) if isinstance(page, dict) else None


async def _ign_game_wiki(client: httpx.AsyncClient, slug: str):
    """The guide IGN's own page for a game links to: (wiki slug, failed). IGN keeps a page per game at
    www.ign.com/games/<slug>, and that page names the game's guide however oddly it's filed (Marvel's Spider-Man:
    Miles Morales's is spider-man-ps5-miles-morales). The slug is None when there's no such page or it links no guide;
    `failed` is True when IGN couldn't be reached or answered with an error."""
    try:
        res = await client.get(f"https://www.ign.com/games/{slug}")
    except Exception:
        return None, True
    if res.status_code == 404:
        return None, False
    if res.status_code >= 400:
        return None, True
    return _ign_game_page_wiki(res.text), False


async def lookup_walkthrough(title: str, slugs: Optional[list] = None, only_slugs: bool = False) -> Optional[dict]:
    """The game's walkthrough in IGN's guide, chapter by chapter (see _ign_walkthrough_from_page), or an empty dict
    when IGN has no guide for it or the guide has no walkthrough. None when IGN couldn't be reached, so the item's
    page asks again on a later visit rather than saving "no walkthrough".

    Tried in turn: `slugs` (the guide chosen for it earlier), the guide at the title's own address, the guide IGN's
    page for the game links to, then the title without a brand ("Marvel's"). With `only_slugs` only `slugs` are
    tried (a guide picked from the options)."""
    first = [slug for slug in slugs or [] if slug]
    own = [] if only_slugs else [slug for slug in _metacritic_slugs(title) if slug]
    unbranded = [] if only_slugs else [slug for slug in _metacritic_slugs(_without_brand(title)) if slug]
    if not (first or own or unbranded):
        return {}
    tried = set()
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Pixelated/1.0"}) as client:

            async def wikis(candidates: list):
                """The first of these guides that exists: (walkthrough, failed); (None, False) when none do."""
                for slug in candidates:
                    if slug in tried:
                        continue
                    tried.add(slug)
                    found, failed = await _ign_guide(client, slug)
                    if failed or found is not None:
                        return found, failed
                return None, False

            found, failed = await wikis(first + own)
            if failed:
                return None
            if found is not None:
                return found
            for slug in own + unbranded:
                linked, failed = await _ign_game_wiki(client, slug)
                if failed:
                    return None
                if linked:
                    found, failed = await wikis([linked])
                    if failed:
                        return None
                    if found is not None:
                        return found
            found, failed = await wikis(unbranded)
            if failed:
                return None
            if found is not None:
                return found
    except Exception:
        return None
    return {}


async def _igdb_other_names(igdb_id: Optional[int]) -> list:
    """Other names IGN may file a game's guide under, from IGDB: the game it remakes or remasters, the game it's an
    edition of, and its other titles. Empty when IGDB isn't set up or can't be reached."""
    if not igdb_id:
        return []
    names = []
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return []
            gid = int(igdb_id)
            original = await client.post(
                "https://api.igdb.com/v4/games",
                headers=headers,
                content=f"where remakes = ({gid}) | remasters = ({gid}); fields name; limit 3;",
            )
            if original.status_code < 400:
                names += [g.get("name") for g in original.json() or []]
            own = await client.post(
                "https://api.igdb.com/v4/games",
                headers=headers,
                content=f"where id = {gid}; fields version_parent.name,parent_game.name,alternative_names.name; limit 1;",
            )
            if own.status_code < 400:
                for game in own.json() or []:
                    names += [(game.get(key) or {}).get("name") for key in ("version_parent", "parent_game")]
                    names += [a.get("name") for a in (game.get("alternative_names") or [])[:4]]
    except Exception:
        pass
    found = []
    for name in names:
        name = str(name or "").strip()
        if name and name not in found:
            found.append(name)
    return found


async def lookup_walkthrough_options(title: str, igdb_id: Optional[int] = None, query: str = "") -> dict:
    """IGN guides with a walkthrough that may be this game's, for the user to choose from when its own title finds
    none: {"options": [{"slug", "title", "url", "chapters"}, ...], "retry": bool}.

    Without `query` they're found from the title and the other names IGDB has for the game (see _igdb_other_names);
    with one, from that name instead, or just that guide when it's a link to an IGN guide (or the guide an IGN game
    page links to, for a link to that). For each name, the guide IGN's page for the game links to comes first.
    "retry" is True when IGN couldn't be reached for some of them and none were found."""
    linked = ign_wiki_slug(query) if _IGN_WIKI_LINK.search(query or "") else None
    game_link = _IGN_GAME_LINK.search(query or "")
    if linked:
        slugs, game_pages = [linked], []
    elif game_link:
        slugs, game_pages = [], [game_link.group(1).lower()]
    else:
        names = [query] if query else [title, *(await _igdb_other_names(igdb_id))]
        slugs = _ign_candidate_slugs(names)
        game_pages = _ign_name_slugs(names)[:_IGN_GAME_PAGES_TRIED]
    if not slugs and not game_pages:
        return {"options": [], "retry": False}

    limit = asyncio.Semaphore(6)
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "Pixelated/1.0"}) as client:

            async def one(slug: str):
                async with limit:
                    return await _ign_guide(client, slug)

            async def game_page(slug: str):
                async with limit:
                    return await _ign_game_wiki(client, slug)

            # The guides IGN's game pages link to come first: they're IGN's own word on which guide is the game's.
            pages = await asyncio.gather(*(game_page(slug) for slug in game_pages))
            linked_wikis = []
            for wiki, _failed in pages:
                if wiki and wiki not in linked_wikis:
                    linked_wikis.append(wiki)
            slugs = linked_wikis + [slug for slug in slugs if slug not in linked_wikis]
            answers = await asyncio.gather(*(one(slug) for slug in slugs))
    except Exception:
        return {"options": [], "retry": True}
    answers = list(answers) + [(None, failed) for _wiki, failed in pages]

    options, seen = [], set()
    for found, _failed in answers:
        if not found or not found.get("chapters"):
            continue
        slug = ign_wiki_slug(found.get("url") or "")
        if not slug or slug in seen:
            continue
        seen.add(slug)
        options.append({
            "slug": slug,
            "title": found.get("title") or slug,
            "url": found.get("url"),
            "chapters": len(found["chapters"]),
        })
    return {"options": options, "retry": not options and any(failed for _found, failed in answers)}


async def lookup_combined_title(title: str):
    """Games matching a title for the add page: IGDB's, or RAWG's when IGDB has none (or isn't set up or reachable).

    Only one source is used, so a game is never listed twice. "source" says which one answered; "errors" has each
    source's problem, if any (RAWG's only when it was asked)."""
    igdb = await lookup_igdb_title(title)
    results = igdb.get("results") or []
    rawg = {"results": [], "error": None}
    if not results:
        rawg = await lookup_rawg_title(title)
        results = rawg.get("results") or []
    return {
        "results": results,
        "source": (results[0].get("source") if results else None),
        "errors": {"igdb": igdb.get("error"), "rawg": rawg.get("error")},
    }


def normalize_barcode(value: str) -> str:
    return re.sub(r"\D+", "", str(value or ""))


async def lookup_upcitemdb_barcode(barcode: str):
    normalized = normalize_barcode(barcode)
    if len(normalized) < 8:
        return {"results": [], "error": "invalid_barcode"}

    api_key = os.getenv("UPCITEMDB_API_KEY", "").strip()
    endpoint = "https://api.upcitemdb.com/prod/v1/lookup" if api_key else "https://api.upcitemdb.com/prod/trial/lookup"
    headers = {
        "User-Agent": "Pixelated/1.0",
        "Accept": "application/json",
    }
    if api_key:
        headers["Authorization"] = api_key

    try:
        async with httpx.AsyncClient(timeout=12, headers=headers) as client:
            response = await client.get(endpoint, params={"upc": normalized})
        if response.status_code >= 400:
            return {"results": [], "error": f"upcitemdb_status_{response.status_code}"}

        payload = response.json()
        items = payload.get("items", []) if isinstance(payload, dict) else []
        results = []
        for item in items[:5]:
            title = (item.get("title") or item.get("product_name") or "").strip()
            if not title:
                continue
            images = item.get("images") or []
            results.append(
                {
                    "source": "upcitemdb",
                    "title": title,
                    "brand": item.get("brand"),
                    "description": item.get("description") or item.get("category"),
                    "cover_url": images[0] if images else None,
                }
            )
        return {"results": results, "error": None}
    except Exception as e:
        return {"results": [], "error": str(e)}

async def lookup_comicvine_title(title: str):
    api_key = _env_any("COMICVINE_API_KEY")
    if not api_key:
        return {"error": "ComicVine API key not configured", "results": []}

    try:
        async with httpx.AsyncClient(timeout=15, headers={"User-Agent": "Pixelated/1.0"}) as client:
            response = await client.get(
                "https://comicvine.gamespot.com/api/search/",
                params={
                    "api_key": api_key,
                    "format": "json",
                    "query": title,
                    "resources": "issue",
                    "limit": 8,
                },
            )
        if response.status_code >= 400:
            return {"error": f"comicvine_status_{response.status_code}", "results": []}

        payload = response.json()
        items = payload.get("results", [])
        results = []
        for item in items:
            issue_number = item.get("issue_number")
            volume = item.get("volume", {}).get("name", "")
            title_text = item.get("name") or f"{volume} #{issue_number}"
            image_url = item.get("image", {}).get("medium_url")
            
            publisher_name = None
            if item.get("volume") and isinstance(item.get("volume"), dict):
                pub = item.get("volume").get("publisher")
                if pub and isinstance(pub, dict):
                    publisher_name = pub.get("name")

            results.append(
                {
                    "source": "comicvine",
                    "comicvine_id": str(item.get("id")),
                    "title": title_text,
                    "release_date": item.get("cover_date"),
                    "cover_url": image_url,
                    "description": item.get("description", ""),
                    "publisher": publisher_name,
                }
            )
        return {"results": results, "error": None}
    except Exception as e:
        return {"error": str(e), "results": []}


async def _lookup_ebay_search_title(title: str, category: str):
    token = await get_ebay_token()
    if not token:
        return {"error": "eBay API credentials missing. Please set them in settings.", "results": []}

    try:
        # Clean query: Avoid redundant category words if already in title
        title_norm = title.lower()
        cat_norm = category.lower()
        if cat_norm in title_norm:
            query = title
        else:
            query = f"{title} {category}".strip()

        params = {"q": query, "limit": "12"}
        headers = {"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_AU"}

        async def _do_search(search_query):
            async with httpx.AsyncClient(timeout=15) as client:
                search_params = {**params, "q": search_query}
                res = await client.get("https://api.ebay.com/buy/browse/v1/item_summary/search", params=search_params, headers=headers)
                if res.status_code >= 400:
                    return []
                return res.json().get("itemSummaries", [])

        items = await _do_search(query)
        
        # Fallback to search with just the title if no results found with category hint
        if not items and " " in query:
             items = await _do_search(title)

        results = []
        for item in items:
            image_url = item.get("image", {}).get("imageUrl")
            if not image_url and item.get("thumbnailImages"):
                image_url = item["thumbnailImages"][0].get("imageUrl")
            
            # Extract brand/manufacturer
            brand = item.get("brand")
            if not brand:
                aspects = item.get("localizedAspects", [])
                for a in aspects:
                    if a.get("name") in ("Brand", "Manufacturer", "Marke"):
                        brand = a.get("value")
                        break
                
            results.append(
                {
                    "source": "ebay",
                    "title": item.get("title", ""),
                    "release_date": None,
                    "cover_url": image_url,
                    "description": item.get("shortDescription", ""),
                    "publisher": brand,
                    "ebay_item_id": item.get("itemId"),
                }
            )
        return {"results": results, "error": None}
    except Exception as e:
        return {"error": str(e), "results": []}

async def lookup_hobbydb_title(title: str):
    # Fallback to eBay for Funko Pop metadata
    res = await _lookup_ebay_search_title(title, "Funko Pop")
    for r in res.get("results", []):
        r["source"] = "hobbydb" # Mask source so the frontend Maps it correctly
        r["hobbydb_id"] = r.pop("ebay_item_id", None)
    return res

async def lookup_mfc_title(title: str):
    # Fallback to eBay for Anime Figure metadata
    res = await _lookup_ebay_search_title(title, "Anime Figure")
    for r in res.get("results", []):
        r["source"] = "mfc" # Mask source
        r["mfc_id"] = r.pop("ebay_item_id", None)
    return res
