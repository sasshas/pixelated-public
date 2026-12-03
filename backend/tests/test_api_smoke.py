import json
import os
import sqlite3
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class ApiSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The database and uploads folder are a temporary pair set up in backend/tests/__init__.py.
        from backend.main import app

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def _db_path(self) -> str:
        url = os.environ["DATABASE_URL"]
        if url.startswith("sqlite:///"):
            return url.replace("sqlite:///", "", 1)
        return url

    def _insert_price_catalog(self, *, title: str, platform: str, loose_aud: float):
        with sqlite3.connect(self._db_path()) as con:
            con.execute(
                """
                INSERT INTO price_catalog
                    (pricecharting_id, title, platform, loose_usd, cib_usd, new_usd,
                     loose_aud, cib_aud, new_aud, page_url, scraped_at, changed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (
                    "",
                    title,
                    platform,
                    None,
                    None,
                    None,
                    float(loose_aud),
                    None,
                    None,
                    None,
                ),
            )
            con.commit()

    def _platform_by_name(self, preferred: str):
        platforms = self.client.get("/api/platforms").json()
        wanted = preferred.strip().lower()
        for platform in platforms:
            if platform["name"].strip().lower() == wanted:
                return platform
        return platforms[0]

    def test_core_routes(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

        r = self.client.get("/spa/route/test")
        self.assertEqual(r.status_code, 200)

        r = self.client.get("/api/platforms")
        self.assertEqual(r.status_code, 200)
        platforms = r.json()
        self.assertTrue(len(platforms) > 0)

        payload = {
            "title": "Smoke Test Game",
            "platform_id": platforms[0]["id"],
            "item_type": "game",
            "is_wishlist": False,
        }
        r = self.client.post("/api/games", json=payload)
        self.assertEqual(r.status_code, 200)
        game_id = r.json()["id"]

        r = self.client.get(f"/api/games/{game_id}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["id"], game_id)

        updated = payload | {"title": "Smoke Test Updated"}
        r = self.client.put(f"/api/games/{game_id}", json=updated)
        self.assertEqual(r.status_code, 200)

        r = self.client.get("/api/stats")
        self.assertEqual(r.status_code, 200)
        self.assertIn("total_games", r.json())

        r = self.client.get("/api/settings/info")
        self.assertEqual(r.status_code, 200)
        self.assertIn("version", r.json())

        r = self.client.delete(f"/api/games/{game_id}")
        self.assertEqual(r.status_code, 200)

    def test_backdrop_lookup_and_update(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Backdrop Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("backdrop_url"))

            art = "https://images.igdb.com/igdb/image/upload/t_1080p/abc.jpg"
            with patch("backend.api.routes.lookup.lookup_backdrop", new=AsyncMock(return_value=art)), patch(
                "backend.api.routes.lookup.cache_remote_cover", new=AsyncMock(return_value="/uploads/abc.jpg")
            ):
                r = self.client.post(f"/api/games/{game_id}/backdrop")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["backdrop_url"], "/uploads/abc.jpg")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["backdrop_url"], "/uploads/abc.jpg")

            # An update that doesn't mention the backdrop keeps it; an empty string removes it.
            self.client.put(f"/api/games/{game_id}", json={"notes": "hi"})
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["backdrop_url"], "/uploads/abc.jpg")
            self.client.put(f"/api/games/{game_id}", json={"backdrop_url": ""})
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["backdrop_url"], "")

            # Nothing found: 404, and the item is marked so the page doesn't search again.
            self.client.put(f"/api/games/{game_id}", json={"backdrop_url": "/uploads/old.jpg"})
            with patch("backend.api.routes.lookup.lookup_backdrop", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/backdrop")
            self.assertEqual(r.status_code, 404)
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["backdrop_url"], "")

            self.assertEqual(self.client.post("/api/games/999999/backdrop").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_rematch_clears_what_was_looked_up_for_the_old_game(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Rematch Test", "platform_id": platforms[0]["id"], "item_type": "game", "igdb_id": 111}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            self.client.put(f"/api/games/{game_id}", json={"backdrop_url": "/uploads/old.jpg"})
            with sqlite3.connect(self._db_path()) as con:
                con.execute(
                    "UPDATE games SET scores = '{}', trailer_key = 'abc', age_rating = 'PEGI 12' WHERE id = ?",
                    (game_id,),
                )

            # Saving the same match keeps them.
            self.client.put(f"/api/games/{game_id}", json={"title": "Rematch Test", "igdb_id": 111, "notes": "hi"})
            page = self.client.get(f"/api/games/{game_id}").json()
            self.assertEqual(page["backdrop_url"], "/uploads/old.jpg")
            self.assertEqual(page["trailer_key"], "abc")

            # A different game: cleared, so the page looks them up again.
            self.client.put(f"/api/games/{game_id}", json={"title": "Rematch Test 2", "igdb_id": 222})
            page = self.client.get(f"/api/games/{game_id}").json()
            for key in ("backdrop_url", "scores", "trailer_key", "age_rating", "time_to_beat", "walkthrough"):
                self.assertIsNone(page.get(key), key)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_scores_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Scores Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("scores"))

            found = {"metacritic": 91.0, "igdb_critics": 88.4, "igdb_critics_count": 20}
            with patch("backend.api.routes.lookup.lookup_scores", new=AsyncMock(return_value=found)):
                r = self.client.post(f"/api/games/{game_id}/scores")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["scores"], found)
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["scores"]), found)

            # An update that doesn't mention scores keeps them.
            self.client.put(f"/api/games/{game_id}", json={"notes": "hi"})
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["scores"]), found)

            # Nothing found: saved as "{}" so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_scores", new=AsyncMock(return_value={})):
                r = self.client.post(f"/api/games/{game_id}/scores")
            self.assertEqual(r.json()["scores"], {})
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["scores"], "{}")

            self.assertEqual(self.client.post("/api/games/999999/scores").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_trailer_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Trailer Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("trailer_key"))

            with patch("backend.api.routes.lookup.lookup_trailer", new=AsyncMock(return_value="dQw4w9WgXcQ")):
                r = self.client.post(f"/api/games/{game_id}/trailer")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["trailer_key"], "dQw4w9WgXcQ")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["trailer_key"], "dQw4w9WgXcQ")

            # Nothing found: 404, and the item is marked so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_trailer", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/trailer")
            self.assertEqual(r.status_code, 404)
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["trailer_key"], "")

            self.assertEqual(self.client.post("/api/games/999999/trailer").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_time_to_beat_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Time Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("time_to_beat"))

            found = {"main": 12.5, "extra": 18.25, "complete": 31.0, "count": 40, "igdb_id": 1942}
            with patch("backend.api.routes.lookup.lookup_time_to_beat", new=AsyncMock(return_value=found)):
                r = self.client.post(f"/api/games/{game_id}/time-to-beat")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["time_to_beat"], found)
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["time_to_beat"]), found)

            # An update that doesn't mention it keeps it.
            self.client.put(f"/api/games/{game_id}", json={"notes": "hi"})
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["time_to_beat"]), found)

            # Nothing found: saved as "{}" so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_time_to_beat", new=AsyncMock(return_value={})):
                r = self.client.post(f"/api/games/{game_id}/time-to-beat")
            self.assertEqual(r.json()["time_to_beat"], {})
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["time_to_beat"], "{}")

            # IGDB couldn't be asked: nothing saved, and "retry" so the page asks again later.
            with patch("backend.api.routes.lookup.lookup_time_to_beat", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/time-to-beat")
            self.assertEqual(r.json(), {"time_to_beat": None, "retry": True})
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["time_to_beat"], "{}")

            self.assertEqual(self.client.post("/api/games/999999/time-to-beat").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_age_rating_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Rating Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("age_rating"))

            # IGDB unreachable or not set up: nothing saved, so the page asks again next time.
            with patch("backend.api.routes.lookup.lookup_age_rating", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/age-rating")
            self.assertEqual(r.json(), {"age_rating": None, "retry": True})
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("age_rating"))

            with patch("backend.api.routes.lookup.lookup_age_rating", new=AsyncMock(return_value="MA15+")):
                r = self.client.post(f"/api/games/{game_id}/age-rating")
            self.assertEqual(r.json()["age_rating"], "MA15+")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["age_rating"], "MA15+")

            # None found: saved as "" so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_age_rating", new=AsyncMock(return_value="")):
                self.client.post(f"/api/games/{game_id}/age-rating")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["age_rating"], "")

            self.assertEqual(self.client.post("/api/games/999999/age-rating").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_overview_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Overview Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            # New items with no overview haven't been looked up yet.
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("description"))

            # Neither IGDB nor RAWG could be asked: nothing saved, so the page asks again next time.
            with patch("backend.api.routes.lookup.lookup_overview", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/overview")
            self.assertEqual(r.json(), {"description": None, "retry": True})
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("description"))

            # None found: saved as "" so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_overview", new=AsyncMock(return_value="")):
                self.client.post(f"/api/games/{game_id}/overview")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["description"], "")

            with patch("backend.api.routes.lookup.lookup_overview", new=AsyncMock(return_value="A plumber saves a princess.")):
                r = self.client.post(f"/api/games/{game_id}/overview")
            self.assertEqual(r.json()["description"], "A plumber saves a princess.")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["description"], "A plumber saves a princess.")

            # An overview already there (typed in, or found before) is kept.
            self.client.put(f"/api/games/{game_id}", json={"description": "My own words."})
            with patch("backend.api.routes.lookup.lookup_overview", new=AsyncMock(return_value="Something else.")):
                r = self.client.post(f"/api/games/{game_id}/overview")
            self.assertEqual(r.json()["description"], "My own words.")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["description"], "My own words.")

            self.assertEqual(self.client.post("/api/games/999999/overview").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_overview_from_igdb_then_rawg(self):
        """IGDB's summary is used first; RAWG's description when IGDB has none; "" when neither has one; None only
        when neither could be asked."""
        import asyncio
        from backend.services import lookup_service as ls

        def run(igdb, rawg):
            with patch.object(ls, "_igdb_overview", new=AsyncMock(return_value=igdb)),                  patch.object(ls, "_rawg_overview", new=AsyncMock(return_value=rawg)):
                return asyncio.run(ls.lookup_overview("Some Game", 42))

        self.assertEqual(run("From IGDB.", "From RAWG."), "From IGDB.")
        self.assertEqual(run("", "From RAWG."), "From RAWG.")
        self.assertEqual(run(None, "From RAWG."), "From RAWG.")
        self.assertEqual(run("", ""), "")
        self.assertEqual(run(None, ""), "")
        self.assertEqual(run("", None), "")
        self.assertIsNone(run(None, None))

    def test_acb_rating_from_igdb_age_ratings(self):
        """The Australian rating is picked out of IGDB's age ratings, in its new and its old shape."""
        from backend.services.lookup_service import _acb_rating

        pegi = {"organization": {"id": 2, "name": "PEGI"}, "rating_category": {"rating": "18"}}
        acb = {"organization": {"id": 7, "name": "ACB"}, "rating_category": {"rating": "MA15"}}
        self.assertEqual(_acb_rating([pegi, acb]), "MA15+")
        self.assertEqual(_acb_rating([{"organization": 7, "rating_category": {"rating": "R18"}}]), "R18+")
        self.assertEqual(_acb_rating([{"category": 7, "rating": 25}]), "PG")
        self.assertEqual(_acb_rating([pegi]), "")
        self.assertEqual(_acb_rating(None), "")

    def test_walkthrough_lookup(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {"title": "Walkthrough Test", "platform_id": platforms[0]["id"], "item_type": "game", "is_wishlist": False}
        game_id = self.client.post("/api/games", json=payload).json()["id"]
        try:
            self.assertIsNone(self.client.get(f"/api/games/{game_id}").json().get("walkthrough"))

            found = {
                "title": "Walkthrough Test",
                "url": "https://www.ign.com/wikis/walkthrough-test/Walkthrough",
                "chapters": [{"title": "Chapter 1", "url": "https://www.ign.com/wikis/walkthrough-test/Chapter_1", "parts": []}],
            }
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=AsyncMock(return_value=found)):
                r = self.client.post(f"/api/games/{game_id}/walkthrough")
            self.assertEqual(r.json()["walkthrough"], found)
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["walkthrough"]), found)
            # The collection's list leaves it out: only the item's page shows it.
            listed = next(g for g in self.client.get("/api/games").json() if g["id"] == game_id)
            self.assertNotIn("walkthrough", listed)

            # IGN unreachable: nothing saved, so the page asks again later.
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/walkthrough")
            self.assertTrue(r.json()["retry"])
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["walkthrough"]), found)

            # None on IGN: saved as "{}".
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=AsyncMock(return_value={})):
                self.client.post(f"/api/games/{game_id}/walkthrough")
            self.assertEqual(self.client.get(f"/api/games/{game_id}").json()["walkthrough"], "{}")

            # A guide picked from the options (as a link): only that one is looked up, and it's saved.
            picked = {**found, "url": "https://www.ign.com/wikis/picked-guide/Walkthrough"}
            lookup = AsyncMock(return_value=picked)
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=lookup):
                r = self.client.post(f"/api/games/{game_id}/walkthrough", params={"slug": "https://www.ign.com/wikis/picked-guide/Kokiri"})
            self.assertEqual(r.json()["walkthrough"], picked)
            self.assertEqual(lookup.await_args.args[1], ["picked-guide"])
            self.assertTrue(lookup.await_args.kwargs["only_slugs"])
            # A later refresh tries the picked guide before the title.
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=lookup):
                self.client.post(f"/api/games/{game_id}/walkthrough")
            self.assertEqual(lookup.await_args.args, ("Walkthrough Test", ["picked-guide"]))
            # A picked guide without a walkthrough leaves the saved one alone.
            with patch("backend.api.routes.lookup.lookup_walkthrough", new=AsyncMock(return_value={})):
                self.client.post(f"/api/games/{game_id}/walkthrough", params={"slug": "empty-guide"})
            self.assertEqual(json.loads(self.client.get(f"/api/games/{game_id}").json()["walkthrough"]), picked)
            self.assertEqual(self.client.post(f"/api/games/{game_id}/walkthrough", params={"slug": "Not a guide!"}).status_code, 400)

            options = {"options": [{"slug": "picked-guide", "title": "Picked", "url": picked["url"], "chapters": 1}], "retry": False}
            finder = AsyncMock(return_value=options)
            with patch("backend.api.routes.lookup.lookup_walkthrough_options", new=finder):
                r = self.client.get(f"/api/games/{game_id}/walkthrough/options", params={"q": " Another name "})
            self.assertEqual(r.json(), options)
            self.assertEqual(finder.await_args.args, ("Walkthrough Test", None, "Another name"))
            self.assertEqual(self.client.get("/api/games/999999/walkthrough/options").status_code, 404)

            self.assertEqual(self.client.post("/api/games/999999/walkthrough").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_walkthrough_from_ign_page(self):
        """The main walkthrough section is picked over a DLC's, and its chapters keep their order and parts."""
        from backend.services.lookup_service import _ign_walkthrough_from_page

        navigation = [
            {"label": "Guide", "url": "", "subnav": []},
            {"label": "The DLC - Walkthrough", "url": "DLC", "subnav": [{"label": "DLC 1", "url": "DLC_1"}]},
            {"label": "Walkthrough and Mission List", "url": "Walkthrough_and_Mission_List", "subnav": [
                {"label": "Chapter 1", "url": "Chapter_1", "subnav": [{"label": "Outlaws from the West", "url": "Outlaws"}]},
                {"label": "Isma&apos;s Grove", "url": "Isma%27s_Grove", "subnav": []},
            ]},
        ]
        page_data = {"props": {"pageProps": {"page": {"wikiSlug": "rdr", "name": "Red Dead", "navigation": navigation}}}}
        page = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(page_data)}</script>'
        found = _ign_walkthrough_from_page(page)
        self.assertEqual(found["url"], "https://www.ign.com/wikis/rdr/Walkthrough_and_Mission_List")
        self.assertEqual([c["title"] for c in found["chapters"]], ["Chapter 1", "Isma's Grove"])
        self.assertEqual(found["chapters"][0]["parts"], [{"title": "Outlaws from the West", "url": "https://www.ign.com/wikis/rdr/Outlaws"}])
        self.assertEqual(found["chapters"][1]["url"], "https://www.ign.com/wikis/rdr/Isma%27s_Grove")

        no_walkthrough = {"props": {"pageProps": {"page": {"wikiSlug": "x", "navigation": [navigation[0]]}}}}
        self.assertEqual(_ign_walkthrough_from_page(f'<script id="__NEXT_DATA__">{json.dumps(no_walkthrough)}</script>'), {})
        self.assertIsNone(_ign_walkthrough_from_page("<html>not a wiki</html>"))

    def test_walkthrough_candidate_slugs(self):
        """A remake's guide is looked for under its name, the name after the colon, the original's, and with 3D/HD."""
        from backend.services.lookup_service import _ign_candidate_slugs, ign_wiki_slug

        slugs = _ign_candidate_slugs(["The Legend of Zelda: Ocarina of Time Remake"])
        for slug in ("the-legend-of-zelda-ocarina-of-time-remake", "ocarina-of-time-remake", "the-legend-of-zelda-ocarina-of-time-3d"):
            self.assertIn(slug, slugs)
        self.assertEqual(slugs[0], "the-legend-of-zelda-ocarina-of-time-remake")
        self.assertNotIn("the-legend-of-zelda-ocarina-of-time-remake-remake", slugs)
        self.assertLessEqual(len(_ign_candidate_slugs(["A B: C D", "E F: G H Remastered", "I J", "K L HD", "M N"])), 30)
        self.assertEqual(ign_wiki_slug("https://www.ign.com/wikis/elden-ring/Walkthrough"), "elden-ring")
        self.assertEqual(ign_wiki_slug("elden-ring"), "elden-ring")
        self.assertIsNone(ign_wiki_slug("Elden Ring"))

    def test_walkthrough_without_brand(self):
        """IGN leaves "Marvel's" out of Miles Morales's guide address, so the name is also tried without it; a word
        like "Assassin's" isn't a brand and stays."""
        import asyncio

        from backend.services import lookup_service
        from backend.services.lookup_service import _ign_candidate_slugs, _without_brand

        self.assertEqual(_without_brand("Marvel’s Spider-Man: Miles Morales"), "Spider-Man: Miles Morales")
        self.assertEqual(_without_brand("Tom Clancy's The Division 2"), "The Division 2")
        self.assertEqual(_without_brand("Assassin's Creed Valhalla"), "")
        self.assertIn("spider-man-miles-morales", _ign_candidate_slugs(["Marvel's Spider-Man: Miles Morales"]))

        found = {"title": "Miles", "url": "https://www.ign.com/wikis/spider-man-ps5-miles-morales/Walkthrough", "chapters": [{}]}

        async def guide(_client, slug):
            return (found if slug == "spider-man-miles-morales" else None), False

        with patch.object(lookup_service, "_ign_guide", new=AsyncMock(side_effect=guide)), patch.object(
            lookup_service, "_ign_game_wiki", new=AsyncMock(return_value=(None, False))
        ):
            self.assertEqual(asyncio.run(lookup_service.lookup_walkthrough("Marvel's Spider-Man: Miles Morales")), found)

    def test_walkthrough_from_ign_game_page(self):
        """The guide IGN's page for the game links to is used when the title's own address has no guide."""
        import asyncio

        from backend.services import lookup_service
        from backend.services.lookup_service import _ign_game_page_wiki

        def game_page(wiki):
            data = {"props": {"pageProps": {"page": {"name": "Spider-Man: Miles Morales", "wikiSlug": wiki}}}}
            return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script>'

        self.assertEqual(_ign_game_page_wiki(game_page("spider-man-ps5-miles-morales")), "spider-man-ps5-miles-morales")
        self.assertIsNone(_ign_game_page_wiki(game_page(None)))
        self.assertIsNone(_ign_game_page_wiki("<html>no data</html>"))

        found = {"title": "Miles", "url": "https://www.ign.com/wikis/spider-man-ps5-miles-morales/Walkthrough", "chapters": [{}]}

        async def guide(_client, slug):
            return (found if slug == "spider-man-ps5-miles-morales" else None), False

        async def game_wiki(_client, slug):
            return ("spider-man-ps5-miles-morales" if slug == "spider-man-miles-morales" else None), False

        with patch.object(lookup_service, "_ign_guide", new=AsyncMock(side_effect=guide)), patch.object(
            lookup_service, "_ign_game_wiki", new=AsyncMock(side_effect=game_wiki)
        ):
            self.assertEqual(asyncio.run(lookup_service.lookup_walkthrough("Spider-Man: Miles Morales")), found)
            options = asyncio.run(lookup_service.lookup_walkthrough_options("Spider-Man: Miles Morales"))
            self.assertEqual([o["slug"] for o in options["options"]], ["spider-man-ps5-miles-morales"])
            linked = asyncio.run(lookup_service.lookup_walkthrough_options("x", query="https://www.ign.com/games/spider-man-miles-morales"))
            self.assertEqual([o["slug"] for o in linked["options"]], ["spider-man-ps5-miles-morales"])
        # No guide anywhere: an empty answer, not a retry.
        with patch.object(lookup_service, "_ign_guide", new=AsyncMock(return_value=(None, False))), patch.object(
            lookup_service, "_ign_game_wiki", new=AsyncMock(return_value=(None, False))
        ):
            self.assertEqual(asyncio.run(lookup_service.lookup_walkthrough("LEGO Horizon Adventures")), {})

    def test_time_to_beat_from_igdb(self):
        """IGDB's seconds become hours; a game with no submitted times gives nothing."""
        import asyncio

        from backend.services import lookup_service

        class FakeResponse:
            def __init__(self, data):
                self.status_code = 200
                self._data = data

            def json(self):
                return self._data

        posted = []

        def fake_client(rows):
            class FakeClient:
                def __init__(self, *args, **kwargs):
                    pass

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *exc):
                    return False

                async def post(self, url, headers=None, content=None):
                    posted.append((url, content))
                    if url.endswith("/games"):
                        return FakeResponse([{"id": 7, "name": "Other Game"}, {"id": 1942, "name": "The Witcher 3"}])
                    return FakeResponse(rows)

            return FakeClient

        rows = [{"game_id": 1942, "hastily": 45000, "normally": 65700, "completely": 111600, "count": 40}]
        with patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value={"Client-ID": "x"})), \
                patch.object(lookup_service.httpx, "AsyncClient", fake_client(rows)):
            found = asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3"))
            self.assertEqual(found, {"main": 12.5, "extra": 18.25, "complete": 31.0, "count": 40, "igdb_id": 1942})
            # The title search picked the matching game, not the first result.
            self.assertIn("where game_id = 1942;", posted[-1][1])

            # With a known IGDB id there's no title search.
            posted.clear()
            asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3", 1942))
            self.assertEqual(len(posted), 1)

        with patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value={"Client-ID": "x"})), \
                patch.object(lookup_service.httpx, "AsyncClient", fake_client([])):
            self.assertEqual(asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3")), {})

        # IGDB's rate limit (or any error) is a failure to ask, not "no times".
        class LimitedClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

            async def post(self, url, headers=None, content=None):
                res = FakeResponse([])
                res.status_code = 429
                return res

        with patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value={"Client-ID": "x"})), \
                patch.object(lookup_service.httpx, "AsyncClient", LimitedClient):
            self.assertIsNone(asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3")))
            self.assertIsNone(asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3", 1942)))
        with patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value=None)):
            self.assertIsNone(asyncio.run(lookup_service.lookup_igdb_time_to_beat("The Witcher 3")))

    def test_time_to_beat_from_howlongtobeat(self):
        """HowLongToBeat's page data becomes hours, and is used when IGDB has no times."""
        import asyncio

        from backend.services import lookup_service

        page_data = {"props": {"pageProps": {"game": {"data": {"game": [
            {"game_id": 21288, "game_name": "Yoshi's Woolly World", "comp_main": 43017, "comp_plus": 64234,
             "comp_100": 110805, "count_comp": 907}
        ]}}}}}
        html = f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(page_data)}</script></html>'
        self.assertEqual(
            lookup_service._hltb_times(html), {"main": 11.95, "extra": 17.84, "complete": 30.78, "count": 907}
        )
        self.assertEqual(lookup_service._hltb_times("<html>no data</html>"), {})

        hltb = {"main": 11.95, "count": 907, "source": "hltb", "hltb_id": 21288}
        igdb = {"main": 12.5, "count": 40, "igdb_id": 1942}
        cases = [
            (igdb, hltb, igdb),  # IGDB's own times come first.
            ({}, hltb, hltb),  # IGDB has none: HowLongToBeat's.
            (None, hltb, hltb),  # IGDB couldn't be asked: HowLongToBeat's.
            ({}, {}, {}),  # Neither has any: saved as none.
            ({}, None, None),  # HowLongToBeat couldn't be asked: try again later.
            (None, {}, None),  # IGDB couldn't be asked: try again later.
        ]
        for from_igdb, from_hltb, expected in cases:
            with patch.object(lookup_service, "lookup_igdb_time_to_beat", new=AsyncMock(return_value=from_igdb)), \
                    patch.object(lookup_service, "lookup_hltb_time_to_beat", new=AsyncMock(return_value=from_hltb)):
                self.assertEqual(asyncio.run(lookup_service.lookup_time_to_beat("Yoshi's Woolly World")), expected)

    def test_404_for_missing_game(self):
        r = self.client.get("/api/games/999999")
        self.assertEqual(r.status_code, 404)

    def test_409_for_duplicate_game(self):
        platforms = self.client.get("/api/platforms").json()
        payload = {
            "title": "Duplicate Test",
            "platform_id": platforms[0]["id"],
            "item_type": "game",
            "is_wishlist": False,
        }

        first = self.client.post("/api/games", json=payload)
        self.assertEqual(first.status_code, 200)
        game_id = first.json()["id"]

        second = self.client.post("/api/games", json=payload)
        self.assertEqual(second.status_code, 409)

        cleanup = self.client.delete(f"/api/games/{game_id}")
        self.assertEqual(cleanup.status_code, 200)

    def test_400_for_invalid_cover_upload(self):
        files = {"file": ("bad.txt", b"not-an-image", "text/plain")}
        r = self.client.post("/api/upload/cover", files=files)
        self.assertEqual(r.status_code, 400)

    def test_games_filters(self):
        platforms = self.client.get("/api/platforms").json()
        platform_id = platforms[0]["id"]

        game_payload = {
            "title": "Filter Test Game",
            "platform_id": platform_id,
            "item_type": "game",
            "is_wishlist": False,
        }
        wish_payload = {
            "title": "Filter Test Wishlist",
            "platform_id": platform_id,
            "item_type": "game",
            "is_wishlist": True,
        }

        g = self.client.post("/api/games", json=game_payload)
        w = self.client.post("/api/games", json=wish_payload)
        self.assertEqual(g.status_code, 200)
        self.assertEqual(w.status_code, 200)
        gid = g.json()["id"]
        wid = w.json()["id"]

        filtered_platform = self.client.get(f"/api/games?platform={platform_id}")
        self.assertEqual(filtered_platform.status_code, 200)
        self.assertTrue(any(item["id"] == gid for item in filtered_platform.json()))

        filtered_wishlist = self.client.get("/api/games?wishlist=true")
        self.assertEqual(filtered_wishlist.status_code, 200)
        self.assertTrue(any(item["id"] == wid for item in filtered_wishlist.json()))
        self.assertFalse(any(item["id"] == gid for item in filtered_wishlist.json()))

        filtered_search = self.client.get("/api/games?search=Filter Test Game")
        self.assertEqual(filtered_search.status_code, 200)
        self.assertTrue(any(item["id"] == gid for item in filtered_search.json()))

        self.client.delete(f"/api/games/{gid}")
        self.client.delete(f"/api/games/{wid}")

    def test_app_page_is_always_checked_for_a_new_version(self):
        from backend.main import FRONTEND_DIR_RESOLVED

        if not (FRONTEND_DIR_RESOLVED / "index.html").is_file():
            self.skipTest("frontend not built")
        for path in ("/", "/collection", "/game/1"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers.get("cache-control"), "no-cache", path)
        if (FRONTEND_DIR_RESOLVED / "sw.js").is_file():
            self.assertEqual(self.client.get("/sw.js").headers.get("cache-control"), "no-cache")

    def test_play_status_set_kept_and_cleared(self):
        platform_id = self.client.get("/api/platforms").json()[0]["id"]
        r = self.client.post(
            "/api/games",
            json={"title": "Status Test Game", "platform_id": platform_id, "item_type": "game", "play_status": "Playing"},
        )
        self.assertEqual(r.status_code, 200)
        gid = r.json()["id"]
        self.assertEqual(self.client.get(f"/api/games/{gid}").json()["play_status"], "playing")

        # Another edit without a status keeps it.
        self.client.put(f"/api/games/{gid}", json={"notes": "still going"})
        self.assertEqual(self.client.get(f"/api/games/{gid}").json()["play_status"], "playing")

        self.client.put(f"/api/games/{gid}", json={"play_status": "paused"})
        self.assertEqual(self.client.get(f"/api/games/{gid}").json()["play_status"], "paused")

        # "" clears it (back to the Backlog); an unknown status is stored as none too.
        self.client.put(f"/api/games/{gid}", json={"play_status": ""})
        self.assertIsNone(self.client.get(f"/api/games/{gid}").json()["play_status"])
        self.client.put(f"/api/games/{gid}", json={"play_status": "finished-ish"})
        self.assertIsNone(self.client.get(f"/api/games/{gid}").json()["play_status"])

        self.client.delete(f"/api/games/{gid}")

    def test_play_next_queue(self):
        platform_id = self.client.get("/api/platforms").json()[0]["id"]
        ids = []
        for n in range(3):
            r = self.client.post(
                "/api/games",
                json={"title": f"Play Next Game {n}", "platform_id": platform_id, "item_type": "game", "play_status": "paused"},
            )
            ids.append(r.json()["id"])
        a, b, c = ids
        game = lambda gid: self.client.get(f"/api/games/{gid}").json()

        # Queuing clears the status (still a Backlog game) and adds it at the end.
        for gid in ids:
            self.client.put(f"/api/games/{gid}", json={"play_next": True})
        self.assertIsNone(game(a)["play_status"])
        places = [game(gid)["play_next"] for gid in ids]
        self.assertEqual(places, sorted(places))
        # Queuing again keeps its place.
        self.client.put(f"/api/games/{a}", json={"play_next": True})
        self.assertEqual(game(a)["play_next"], places[0])

        # Dragged into a new order; a queued game not named follows.
        r = self.client.put("/api/play-next", json={"ids": [c, a, 999999]})
        self.assertEqual(r.status_code, 200)
        order = r.json()["ids"]
        self.assertEqual(order[:2], [c, a])
        self.assertLess(order.index(a), order.index(b))

        # A status takes it out of the queue; so does play_next false.
        self.client.put(f"/api/games/{c}", json={"play_status": "playing"})
        self.assertIsNone(game(c)["play_next"])
        self.client.put(f"/api/games/{a}", json={"play_next": False})
        self.assertIsNone(game(a)["play_next"])
        self.assertIsNotNone(game(b)["play_next"])

        for gid in ids:
            self.client.delete(f"/api/games/{gid}")

    def test_trending_without_igdb_keys(self):
        with patch("backend.services.lookup_service._env_any", return_value=""):
            r = self.client.get("/api/trending")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"rails": [], "error": "igdb_not_configured"})

    def test_search_games_without_igdb_keys(self):
        with patch("backend.services.lookup_service._env_any", return_value=""):
            r = self.client.get("/api/search/games", params={"q": "zelda"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"games": [], "error": "igdb_not_configured"})
        # Nothing typed: nothing looked up, and no error.
        self.assertEqual(self.client.get("/api/search/games").json(), {"games": [], "error": None})

    def test_search_games_from_igdb(self):
        """Main games only, each once, kept even without a cover; quotes can't break out of IGDB's search."""
        import asyncio

        from backend.services import lookup_service

        posted = []

        class FakeResponse:
            status_code = 200

            def json(self):
                return [
                    {"id": 1, "name": "Zelda", "cover": {"image_id": "abc"}, "platforms": [{"abbreviation": "NES"}],
                     "first_release_date": 509328000},
                    {"id": 2, "name": "Zelda (Edition)", "version_parent": 1},
                    {"id": 3, "name": "Zelda Fan Game"},
                    {"id": 1, "name": "Zelda", "cover": {"image_id": "abc"}},
                ]

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

            async def post(self, url, headers=None, content=None):
                posted.append(content)
                return FakeResponse()

        lookup_service._search_cache.clear()
        with patch.object(lookup_service, "_env_any", return_value="x"), \
                patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value={"Client-ID": "x"})), \
                patch.object(lookup_service.httpx, "AsyncClient", FakeClient):
            found = asyncio.run(lookup_service.lookup_search_games('Zelda"; fields *'))
            self.assertIsNone(found["error"])
            self.assertEqual([g["igdb_id"] for g in found["games"]], [1, 3])
            self.assertEqual(found["games"][0]["platforms"], ["NES"])
            self.assertEqual(found["games"][0]["release_date"], "1986-02-21")
            self.assertIsNone(found["games"][1]["cover_url"])
            self.assertTrue(posted[0].startswith('search "Zelda ; fields *";'))
            # The same words again come from the cache.
            asyncio.run(lookup_service.lookup_search_games('zelda"; FIELDS *'))
            self.assertEqual(len(posted), 1)
        lookup_service._search_cache.clear()

    def test_igdb_game_page_without_igdb_keys(self):
        with patch("backend.services.lookup_service._env_any", return_value=""):
            r = self.client.get("/api/igdb/games/1022")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"game": None, "error": "igdb_not_configured"})
        self.assertEqual(self.client.get("/api/igdb/games/zelda").status_code, 422)

    def test_igdb_game_page_from_igdb(self):
        """A game's page: its details, artwork, trailer, times and similar games, then kept; an unknown id is not_found."""
        import asyncio

        from backend.services import lookup_service

        posted = []

        class FakeResponse:
            status_code = 200

            def __init__(self, rows):
                self.rows = rows

            def json(self):
                return self.rows

        game = {
            "id": 1022, "name": "Ocarina", "first_release_date": 911606400, "summary": "Link.", "total_rating": 91.6,
            "total_rating_count": 900, "cover": {"image_id": "cov"}, "artworks": [{"image_id": "art"}],
            "screenshots": [{"image_id": "s1"}, {"image_id": "s2"}],
            "platforms": [{"name": "Nintendo 64", "abbreviation": "N64"}], "genres": [{"name": "Adventure"}],
            "game_modes": [{"name": "Single player"}], "player_perspectives": [{"name": "Third person"}],
            "involved_companies": [
                {"company": {"name": "Nintendo EAD"}, "developer": True, "publisher": False},
                {"company": {"name": "Nintendo"}, "developer": False, "publisher": True},
            ],
            "videos": [{"name": "Gameplay", "video_id": "gp"}, {"name": "Official Trailer", "video_id": "tr"}],
            "age_ratings": [{"organization": {"id": 7, "name": "ACB"}, "rating_category": {"rating": "PG"}}],
            "similar_games": [{"id": 5, "name": "Majora", "cover": {"image_id": "maj"}}, {"id": 6}],
        }

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

            async def post(self, url, headers=None, content=None):
                posted.append(content)
                wanted = "1022" in content
                if url.endswith("game_time_to_beats"):
                    return FakeResponse([{"hastily": 90000, "normally": 0, "completely": 180000, "count": 40}] if wanted else [])
                return FakeResponse([game] if wanted else [])

        lookup_service._game_page_cache.clear()
        with patch.object(lookup_service, "_env_any", return_value="x"), \
                patch.object(lookup_service, "_igdb_headers", new=AsyncMock(return_value={"Client-ID": "x"})), \
                patch.object(lookup_service.httpx, "AsyncClient", FakeClient):
            found = asyncio.run(lookup_service.lookup_game_page(1022))
            self.assertIsNone(found["error"])
            page = found["game"]
            self.assertEqual(page["title"], "Ocarina")
            self.assertEqual(page["release_date"], "1998-11-21")
            self.assertEqual(page["rating"], 92)
            self.assertTrue(page["backdrop_url"].endswith("/t_1080p/art.jpg"))
            self.assertEqual(len(page["screenshots"]), 2)
            self.assertEqual(page["platforms"], [{"name": "Nintendo 64", "abbr": "N64"}])
            self.assertEqual((page["developer"], page["publisher"]), ("Nintendo EAD", "Nintendo"))
            self.assertEqual(page["trailer_key"], "tr")
            self.assertEqual(page["age_rating"], "PG")
            self.assertEqual(page["play_modes"], {"single": True, "perspectives": ["third_person"]})
            self.assertEqual(page["time_to_beat"], {"main": 25.0, "complete": 50.0, "count": 40})
            self.assertEqual([g["igdb_id"] for g in page["similar"]], [5])
            # Kept: the same game again asks IGDB nothing.
            asked = len(posted)
            asyncio.run(lookup_service.lookup_game_page(1022))
            self.assertEqual(len(posted), asked)
            self.assertEqual(asyncio.run(lookup_service.lookup_game_page(9)), {"game": None, "error": "not_found"})
        lookup_service._game_page_cache.clear()

    def test_item_extras_from_the_game_page(self):
        """An item's screenshots and similar games: by its IGDB id, else the search result with its title."""
        import asyncio

        from backend.services import lookup_service

        page = {"game": {"igdb_id": 1022, "screenshots": [{"thumb": "t", "full": "f"}], "similar": [{"igdb_id": 5}]}}
        game_page = AsyncMock(return_value=page)
        search = AsyncMock(return_value={"results": [{"igdb_id": 7, "title": "Ocarina 2"}, {"igdb_id": 1022, "title": "Ocarina"}], "error": None})
        with patch.object(lookup_service, "lookup_game_page", new=game_page), \
                patch.object(lookup_service, "lookup_igdb_title", new=search):
            found = asyncio.run(lookup_service.lookup_item_extras("Anything", 1022))
            self.assertEqual(found, {"igdb_id": 1022, "screenshots": page["game"]["screenshots"], "similar": [{"igdb_id": 5}], "error": None})
            search.assert_not_awaited()
            # No IGDB id: the search result with the same title, not merely the first.
            asyncio.run(lookup_service.lookup_item_extras("Ocarina"))
            game_page.assert_awaited_with(1022)
            # No result with the title: nothing to show.
            self.assertEqual(
                asyncio.run(lookup_service.lookup_item_extras("Majora")),
                {"igdb_id": None, "screenshots": [], "similar": [], "error": "not_found"},
            )
        with patch.object(lookup_service, "lookup_game_page", new=AsyncMock(return_value={"game": None, "error": "igdb_not_configured"})):
            self.assertEqual(asyncio.run(lookup_service.lookup_item_extras("Ocarina", 1022))["error"], "igdb_not_configured")

    def test_item_extras_route(self):
        r = self.client.get("/api/games/999999/extras")
        self.assertEqual(r.status_code, 404)

    def test_lookup_barcode_rejects_invalid_code(self):
        r = self.client.post("/api/lookup/barcode", json={"barcode": "123"})
        self.assertEqual(r.status_code, 400)

    def test_lookup_barcode_returns_existing_game(self):
        platform = self._platform_by_name("xbox one")
        payload = {
            "title": "Barcode Existing Test",
            "platform_id": platform["id"],
            "item_type": "game",
            "barcode": "4005209025098",
            "is_wishlist": False,
        }
        created = self.client.post("/api/games", json=payload)
        self.assertEqual(created.status_code, 200)
        game_id = created.json()["id"]

        with patch(
            "backend.api.routes.lookup.lookup_upcitemdb_barcode",
            new=AsyncMock(return_value={"results": [], "error": None}),
        ):
            r = self.client.post("/api/lookup/barcode", json={"barcode": "4005209025098"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data.get("normalized_barcode"), "4005209025098")
        self.assertEqual(data.get("existing", {}).get("id"), game_id)

        self.client.delete(f"/api/games/{game_id}")

    def test_fetch_market_price_uses_local_catalog_match(self):
        xbox = self._platform_by_name("xbox one")
        title = "UT Local Match Xbox One White Wireless Controller"
        payload = {
            "title": title,
            "platform_id": xbox["id"],
            "item_type": "console",
            "is_wishlist": False,
        }
        created = self.client.post("/api/games", json=payload)
        self.assertEqual(created.status_code, 200)
        game_id = created.json()["id"]

        self._insert_price_catalog(
            title=title,
            platform=xbox["name"].lower(),
            loose_aud=24.49,
        )

        with (
            patch("backend.price_tracker._fetch_pricecharting_scrape", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_ebay_market_price", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_rawg_reference", new=AsyncMock(return_value=None)),
        ):
            r = self.client.post(f"/api/games/{game_id}/fetch-market-price")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data.get("source"), "pricecharting")
        self.assertAlmostEqual(float(data.get("market_price")), 24.49, places=2)
        self.assertEqual(data.get("matched_title"), title)

        history = self.client.get(f"/api/games/{game_id}/price-history")
        self.assertEqual(history.status_code, 200)
        entries = history.json()
        self.assertTrue(any(e.get("source") == "pricecharting" for e in entries))

        self.client.delete(f"/api/games/{game_id}")

    def test_fetch_market_price_rejects_weak_local_match(self):
        xbox = self._platform_by_name("xbox one")
        payload = {
            "title": "UT Non Matching Device ZXQ-771",
            "platform_id": xbox["id"],
            "item_type": "console",
            "is_wishlist": False,
        }
        created = self.client.post("/api/games", json=payload)
        self.assertEqual(created.status_code, 200)
        game_id = created.json()["id"]

        self._insert_price_catalog(
            title="UT Totally Different Sports 2019",
            platform=xbox["name"].lower(),
            loose_aud=199.00,
        )

        with (
            patch("backend.price_tracker._fetch_pricecharting_scrape", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_ebay_market_price", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_rawg_reference", new=AsyncMock(return_value=None)),
        ):
            r = self.client.post(f"/api/games/{game_id}/fetch-market-price")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("error", data)
        self.assertNotIn("market_price", data)

        self.client.delete(f"/api/games/{game_id}")

    def test_fetch_market_price_prefers_same_platform_match(self):
        xbox = self._platform_by_name("xbox one")
        ps5 = self._platform_by_name("playstation 5")
        shared_title = "UT Multi Platform Shared Title"

        payload = {
            "title": shared_title,
            "platform_id": xbox["id"],
            "item_type": "console",
            "is_wishlist": False,
        }
        created = self.client.post("/api/games", json=payload)
        self.assertEqual(created.status_code, 200)
        game_id = created.json()["id"]

        self._insert_price_catalog(
            title=shared_title,
            platform=ps5["name"].lower(),
            loose_aud=77.00,
        )
        self._insert_price_catalog(
            title=shared_title,
            platform=xbox["name"].lower(),
            loose_aud=33.00,
        )

        with (
            patch("backend.price_tracker._fetch_pricecharting_scrape", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_ebay_market_price", new=AsyncMock(return_value=None)),
            patch("backend.price_tracker.fetch_rawg_reference", new=AsyncMock(return_value=None)),
        ):
            r = self.client.post(f"/api/games/{game_id}/fetch-market-price")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertAlmostEqual(float(data.get("market_price")), 33.00, places=2)
        self.assertEqual(data.get("matched_platform"), xbox["name"].lower())

        self.client.delete(f"/api/games/{game_id}")


if __name__ == "__main__":
    unittest.main()
