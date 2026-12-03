"""Every game a company developed or published, from IGDB, for a company's page in the collection
(/collection?company=<name>, "All games").

The company is found on IGDB by each of its names. Names count as the same company the same way the page decides it
(frontend/src/utils/companies.js): case, accents, punctuation and spaces are ignored, and so are legal endings (Inc.,
Ltd., Co., LLC...) and regional arms ("of America", "Europe"). So "Travellers Tales" finds IGDB's "Traveller's Tales"
and "Nintendo" also finds "Nintendo of America". The page sends the company's known aliases too.
"""
import asyncio
import math
import re
import time
import unicodedata
from typing import Optional

import httpx

from .lookup_service import _env_any, _igdb_headers, _igdb_query_text, _to_iso_date

# A company's list of games rarely changes, and its page may be opened often: each answer is kept for half a day.
_TTL = 12 * 60 * 60
_cache: dict = {}

_API = "https://api.igdb.com/v4"
# IGDB gives up to 500 rows a query, and takes up to 10 queries in one multiquery request.
_PAGE = 500
_MULTI = 10
# Enough for the biggest publishers (Nintendo, Sega and Konami have several thousand credits) without running away.
_MAX_PAGES = 40

_LEGAL = {"inc", "incorporated", "ltd", "limited", "llc", "co", "company", "corp", "corporation",
          "gmbh", "sa", "plc", "pty", "ab", "kk"}
_REGIONS = {"america", "europe", "japan", "usa"}

_GAME_FIELDS = (
    "developer,publisher,game.name,game.first_release_date,game.cover.image_id,"
    "game.platforms.abbreviation,game.platforms.name,game.parent_game,game.version_parent"
)


def company_key(name) -> str:
    """A company name tidied up for comparing: "Nintendo of America, Inc." -> "nintendo", "Traveller's Tales" ->
    "travellerstales". The same rules as tidy() in frontend/src/utils/companies.js."""
    text = unicodedata.normalize("NFD", str(name or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"[.']", "", text)
    words = [w for w in re.split(r"[^a-z0-9]+", text) if w]
    while len(words) > 1 and (words[-1] in _LEGAL or words[-1] in _REGIONS or words[-1] == "of"):
        words.pop()
    return "".join(words)


def _name_prefix(name: str) -> Optional[str]:
    """The start of a name's first word, to find IGDB companies spelled a little differently ("Travel" finds both
    "Travellers Tales" and "Traveller's Tales"). None for a first word too short to narrow anything down."""
    match = re.match(r"[A-Za-z0-9]+", str(name or "").strip())
    word = match.group(0) if match else ""
    return word[:6] if len(word) >= 4 else None


def company_catalogue(rows: list) -> list:
    """The games in IGDB involved_companies rows (one row per company per game), each once, newest first.

    Each game has igdb_id, title, release_date (ISO date, or None: not out yet, or unknown), cover_url, platforms
    (short names), roles ("developer", "publisher", or both), kind and editions:
    - kind "game": a game in its own right.
    - kind "addon": DLC or an expansion (it has a parent_game), with parent_id. The page only shows the ones you have.
    - editions: the game's other editions by this company (Definitive Edition, Director's Cut...: they have a
      version_parent), as [{"igdb_id", "title"}], so having one counts as having the game. An edition whose game isn't
      by this company is listed as a game itself.
    Rows for neither role (porting or supporting work) are left out."""
    found: dict = {}
    parents: dict = {}  # game id -> (version_parent, parent_game)
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        game = row.get("game")
        if not isinstance(game, dict) or not game.get("id") or not game.get("name"):
            continue
        roles = [role for role in ("developer", "publisher") if row.get(role)]
        if not roles:
            continue
        entry = found.get(game["id"])
        if entry is None:
            platforms = []
            for platform in game.get("platforms") or []:
                label = (platform.get("abbreviation") or platform.get("name")) if isinstance(platform, dict) else None
                if label and label not in platforms:
                    platforms.append(label)
            image_id = (game.get("cover") or {}).get("image_id")
            entry = found[game["id"]] = {
                "igdb_id": game["id"],
                "title": game["name"],
                "release_date": _to_iso_date(game.get("first_release_date")),
                "cover_url": f"https://images.igdb.com/igdb/image/upload/t_cover_big/{image_id}.jpg" if image_id else None,
                "platforms": platforms,
                "roles": [],
                "kind": "game",
                "editions": [],
            }
            parents[game["id"]] = (game.get("version_parent"), game.get("parent_game"))
        for role in roles:
            if role not in entry["roles"]:
                entry["roles"].append(role)

    games = []
    for game_id, entry in found.items():
        version_parent, parent_game = parents[game_id]
        if version_parent and version_parent in found:
            found[version_parent]["editions"].append({"igdb_id": game_id, "title": entry["title"]})
            continue
        if parent_game:
            entry["kind"] = "addon"
            entry["parent_id"] = parent_game
        games.append(entry)

    games.sort(key=lambda g: g["title"].lower())
    # Newest first; games without a date go after the rest ("" sorts last in reverse).
    return sorted(games, key=lambda g: g["release_date"] or "", reverse=True)


async def _post(client: httpx.AsyncClient, headers: dict, endpoint: str, body: str) -> httpx.Response:
    """One IGDB request, waiting and trying again when IGDB says too many requests at once (it allows four a second)."""
    for attempt in range(4):
        res = await client.post(f"{_API}/{endpoint}", headers=headers, content=body)
        if res.status_code != 429:
            return res
        await asyncio.sleep(1 + attempt)
    return res


async def _queries(client: httpx.AsyncClient, headers: dict, endpoint: str, bodies: list) -> Optional[list]:
    """The results of several queries on one IGDB endpoint, a list per query in the same order, sent 10 at a time
    in multiquery requests (one request each if IGDB refuses those). None when IGDB refused a query."""
    results: list = []
    for start in range(0, len(bodies), _MULTI):
        chunk = bodies[start:start + _MULTI]
        multi = "".join(f'query {endpoint} "q{i}" {{ {body} }};\n' for i, body in enumerate(chunk))
        res = await _post(client, headers, "multiquery", multi)
        if res.status_code < 400:
            named = {str(part.get("name")): part.get("result") or [] for part in res.json() or [] if isinstance(part, dict)}
            results.extend(named.get(f"q{i}", []) for i in range(len(chunk)))
            continue
        for body in chunk:
            await asyncio.sleep(0.25)
            single = await _post(client, headers, endpoint, body)
            if single.status_code >= 400:
                return None
            results.append(single.json() or [])
    return results


async def _find_companies(client: httpx.AsyncClient, headers: dict, names: list) -> Optional[list]:
    """The IGDB companies that are any of these names, by the rules in company_key. None when IGDB refused."""
    keys = {company_key(n) for n in names} - {""}
    exact = " | ".join(f'name ~ "{_igdb_query_text(n)}"' for n in names)
    bodies = [f"fields name; where {exact}; limit 100;"]
    for prefix in sorted({p for p in (_name_prefix(n) for n in names) if p}):
        bodies.append(f'fields name; where name ~ "{_igdb_query_text(prefix)}"*; limit 500;')
    found = await _queries(client, headers, "companies", bodies)
    if found is None:
        return None
    wanted = {n.lower() for n in names}
    companies = {}
    for batch in found:
        for company in batch:
            if not isinstance(company, dict) or not company.get("id"):
                continue
            name = str(company.get("name") or "")
            if name.lower() in wanted or company_key(name) in keys:
                companies[company["id"]] = company
    return list(companies.values())


async def lookup_company_games(names: list) -> dict:
    """Every game a company developed or published, from IGDB, for its page in the collection.

    `names` are the company's names (its usual one, its aliases and the others it is stored under). Returns
    {"companies": the IGDB names found, "games": see company_catalogue, "error": None, or why nothing could be looked
    up}. No company found is not an error: just no games."""
    wanted = sorted({str(n or "").strip() for n in names or [] if str(n or "").strip()}, key=str.lower)[:25]
    if not wanted:
        return {"companies": [], "games": [], "error": "no_name"}
    if not _env_any("IGDB_CLIENT_ID") or not _env_any("IGDB_CLIENT_SECRET"):
        return {"companies": [], "games": [], "error": "igdb_not_configured"}

    cache_key = tuple(n.lower() for n in wanted)
    cached = _cache.get(cache_key)
    if cached and cached[0] > time.time():
        return cached[1]

    def failed(error: str) -> dict:
        return {"companies": [], "games": [], "error": error}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            headers = await _igdb_headers(client)
            if not headers:
                return failed("igdb_token")
            companies = await _find_companies(client, headers, wanted)
            if companies is None:
                return failed("igdb_refused")

            rows: list = []
            if companies:
                ids = ",".join(str(int(c["id"])) for c in companies)
                where = f"where company = ({ids}) & (developer = true | publisher = true);"
                res = await _post(client, headers, "involved_companies/count", where)
                if res.status_code >= 400:
                    return failed(f"igdb_status_{res.status_code}")
                count = int((res.json() or {}).get("count") or 0)
                pages = min(math.ceil(count / _PAGE), _MAX_PAGES)
                bodies = [
                    f"fields {_GAME_FIELDS}; {where} sort id asc; limit {_PAGE}; offset {page * _PAGE};"
                    for page in range(pages)
                ]
                batches = await _queries(client, headers, "involved_companies", bodies)
                if batches is None:
                    return failed("igdb_refused")
                for batch in batches:
                    rows.extend(batch)
    except Exception:
        return failed("igdb_failed")

    result = {
        "companies": sorted({str(c.get("name") or "") for c in companies if c.get("name")}, key=str.lower),
        "games": company_catalogue(rows),
        "error": None,
    }
    _cache[cache_key] = (time.time() + _TTL, result)
    return result
