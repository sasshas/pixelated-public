import asyncio
import json
import os
import sqlite3
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


# One IGDB game as asked for with PLAY_MODES_FIELDS: couch co-op for two on the PS2, online for eight on PC.
IGDB_GAME = {
    "id": 77,
    "name": "Twin Blades",
    "game_modes": [{"name": "Single player"}, {"name": "Multiplayer"}, {"name": "Co-operative"}, {"name": "Split screen"}],
    "player_perspectives": [{"name": "Third person"}, {"name": "Bird view / Isometric"}],
    "multiplayer_modes": [
        {"platform": {"name": "PlayStation 2", "abbreviation": "PS2"}, "offlinecoop": True, "offlinecoopmax": 2,
         "offlinemax": 2, "splitscreen": True, "campaigncoop": True},
        {"platform": {"name": "PC (Microsoft Windows)", "abbreviation": "PC"}, "onlinecoop": True, "onlinecoopmax": 4,
         "onlinemax": 8, "lancoop": True, "dropin": True},
    ],
}


class PlayModesFromIgdbTest(unittest.TestCase):
    def test_game_modes_and_perspectives(self):
        from backend.services.lookup_service import play_modes_from_igdb

        found = play_modes_from_igdb({"game_modes": [{"name": "Single player"}, {"name": "Battle Royale"}],
                                      "player_perspectives": [{"name": "First person"}, {"name": "Virtual Reality"}]})
        self.assertEqual(found, {"single": True, "battle_royale": True, "perspectives": ["first_person", "vr"]})
        self.assertEqual(play_modes_from_igdb({}), {})
        self.assertEqual(play_modes_from_igdb(None), {})

    def test_the_copy_s_platform_is_used(self):
        from backend.services.lookup_service import play_modes_from_igdb

        ps2 = play_modes_from_igdb(IGDB_GAME, "PlayStation 2")
        self.assertEqual(ps2["platform"], "PlayStation 2")
        self.assertEqual(ps2["local_coop"], 2)
        self.assertEqual(ps2["local_versus"], 2)
        self.assertTrue(ps2["split_screen"] and ps2["campaign_coop"] and ps2["coop"] and ps2["single"])
        self.assertNotIn("online_coop", ps2)
        self.assertNotIn("lan", ps2)

        # "PC" is IGDB's "PC (Microsoft Windows)".
        pc = play_modes_from_igdb(IGDB_GAME, "PC")
        self.assertEqual((pc["online_coop"], pc["online_versus"]), (4, 8))
        self.assertTrue(pc["lan"] and pc["drop_in"])
        self.assertNotIn("local_coop", pc)

    def test_every_platform_together_when_none_matches(self):
        from backend.services.lookup_service import play_modes_from_igdb

        found = play_modes_from_igdb(IGDB_GAME, "Nintendo GameCube")
        self.assertNotIn("platform", found)
        self.assertEqual((found["local_coop"], found["online_coop"], found["online_versus"]), (2, 4, 8))
        self.assertEqual(play_modes_from_igdb(IGDB_GAME)["online_versus"], 8)

    def test_co_op_without_a_player_count(self):
        from backend.services.lookup_service import play_modes_from_igdb

        found = play_modes_from_igdb({"multiplayer_modes": [{"offlinecoop": True, "offlinecoopmax": 0}]})
        self.assertIs(found["local_coop"], True)
        self.assertTrue(found["coop"])

    def test_platform_names(self):
        from backend.services.lookup_service import _platform_matches

        self.assertTrue(_platform_matches("Sega Genesis/Mega Drive", {"name": "Sega Mega Drive/Genesis"}))
        self.assertTrue(_platform_matches("PS2", {"name": "PlayStation 2", "abbreviation": "PS2"}))
        self.assertTrue(_platform_matches("GameCube", {"name": "Nintendo GameCube", "abbreviation": "NGC"}))
        self.assertTrue(_platform_matches("Super Nintendo", {"name": "Super Nintendo Entertainment System"}))
        self.assertFalse(_platform_matches("PlayStation 3", {"name": "PlayStation 2", "abbreviation": "PS2"}))
        self.assertFalse(_platform_matches("", {"name": "PlayStation 2"}))

    def test_clean(self):
        from backend.services.lookup_service import clean_play_modes

        self.assertEqual(
            clean_play_modes({"single": True, "coop": "yes", "local_coop": "4", "online_coop": True, "local_versus": 1,
                              "perspectives": ["third_person", "bogus", "third_person"], "evil": "<script>",
                              "edited": True, "igdb_id": 5}),
            {"single": True, "local_coop": 4, "online_coop": True, "perspectives": ["third_person"], "edited": True,
             "igdb_id": 5},
        )
        self.assertEqual(clean_play_modes("nope"), {})


class PlayModesApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.main import app

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def _db(self):
        return sqlite3.connect(os.environ["DATABASE_URL"].replace("sqlite:///", "", 1))

    def _add(self, title: str, **extra) -> int:
        r = self.client.post("/api/games", json={"title": title, "platform_id": 1, "item_type": "game", **extra})
        self.assertIn(r.status_code, (200, 201), r.text)
        return r.json()["id"]

    def _saved(self, game_id: int):
        raw = self.client.get(f"/api/games/{game_id}").json().get("play_modes")
        return None if raw is None else json.loads(raw)

    def test_lookup_endpoint(self):
        game_id = self._add("Play Modes Test")
        try:
            self.assertIsNone(self._saved(game_id))

            # IGDB unreachable or not set up: nothing saved, so the page asks again next time.
            with patch("backend.api.routes.lookup.lookup_play_modes", new=AsyncMock(return_value=None)):
                r = self.client.post(f"/api/games/{game_id}/play-modes")
            self.assertEqual(r.json(), {"play_modes": None, "retry": True})
            self.assertIsNone(self._saved(game_id))

            found = {"single": True, "local_coop": 2, "perspectives": ["third_person"], "igdb_id": 77}
            mock = AsyncMock(return_value=found)
            with patch("backend.api.routes.lookup.lookup_play_modes", new=mock):
                r = self.client.post(f"/api/games/{game_id}/play-modes")
            self.assertEqual(r.json()["play_modes"], found)
            self.assertEqual(self._saved(game_id), found)
            # Asked about with the item's platform, for that platform's player counts.
            platform = self.client.get(f"/api/games/{game_id}").json()["platform_name"]
            self.assertEqual(mock.await_args.args[2], platform or "")

            # Nothing known: saved as "{}" so the page doesn't search again.
            with patch("backend.api.routes.lookup.lookup_play_modes", new=AsyncMock(return_value={})):
                self.client.post(f"/api/games/{game_id}/play-modes")
            self.assertEqual(self._saved(game_id), {})

            self.assertEqual(self.client.post("/api/games/999999/play-modes").status_code, 404)
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_typed_in_by_hand(self):
        game_id = self._add("Play Modes Edit Test")
        try:
            r = self.client.put(f"/api/games/{game_id}", json={"play_modes": {"single": True, "local_coop": 4, "junk": 1}})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(self._saved(game_id), {"single": True, "local_coop": 4, "edited": True})
            # Saving something else keeps them.
            self.client.put(f"/api/games/{game_id}", json={"notes": "hi"})
            self.assertEqual(self._saved(game_id)["local_coop"], 4)
            # Clearing them all is kept as "set by hand, nothing", so they aren't looked up again.
            self.client.put(f"/api/games/{game_id}", json={"play_modes": {}})
            self.assertEqual(self._saved(game_id), {"edited": True})
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_added_with_igdb_s_play_modes(self):
        game_id = self._add("Play Modes Add Test", play_modes={"online_coop": 4, "perspectives": ["first_person"]})
        try:
            self.assertEqual(self._saved(game_id), {"online_coop": 4, "perspectives": ["first_person"]})
        finally:
            self.client.delete(f"/api/games/{game_id}")

    def test_backfill(self):
        from backend import play_modes_backfill as backfill

        by_id = self._add("Backfill By Id", igdb_id=77)
        by_title = self._add("Backfill By Title")
        kept = self._add("Backfill Kept", igdb_id=78)
        with self._db() as con:
            con.execute("UPDATE games SET play_modes = ? WHERE id = ?", (json.dumps({"single": True, "edited": True}), kept))
            # Other games from earlier tests aren't part of this one.
            con.execute("UPDATE games SET play_modes = '{}' WHERE play_modes IS NULL AND id NOT IN (?, ?)", (by_id, by_title))
        try:
            games = AsyncMock(return_value={77: IGDB_GAME})
            title = AsyncMock(return_value={"single": True, "igdb_id": 99})
            with patch.object(backfill, "lookup_play_mode_games", new=games), \
                    patch.object(backfill, "lookup_play_modes", new=title), patch.object(backfill, "_PAUSE", 0):
                saved = asyncio.run(backfill.fill_play_modes())
            self.assertEqual(saved, 2)
            self.assertEqual(sorted(games.await_args.args[0]), [77])
            self.assertEqual(title.await_args.args[0], "Backfill By Title")
            self.assertEqual(self._saved(by_id)["igdb_id"], 77)
            self.assertTrue(self._saved(by_id)["coop"])
            self.assertEqual(self._saved(by_title), {"single": True, "igdb_id": 99})
            self.assertEqual(self._saved(kept), {"single": True, "edited": True})

            # IGDB not set up: nothing saved, to be tried on the next run.
            with self._db() as con:
                con.execute("UPDATE games SET play_modes = NULL WHERE id = ?", (by_id,))
            with patch.object(backfill, "lookup_play_mode_games", new=AsyncMock(return_value=None)):
                self.assertEqual(asyncio.run(backfill.fill_play_modes()), 0)
            self.assertIsNone(self._saved(by_id))
        finally:
            for game_id in (by_id, by_title, kept):
                self.client.delete(f"/api/games/{game_id}")


if __name__ == "__main__":
    unittest.main()
