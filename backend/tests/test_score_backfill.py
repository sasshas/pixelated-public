import asyncio
import json
import os
import sqlite3
import time
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class MetacriticPageTest(unittest.TestCase):
    def test_slugs(self):
        from backend.services.lookup_service import _metacritic_slugs

        self.assertEqual(_metacritic_slugs("Marvel's Wolverine"), ["marvels-wolverine"])
        self.assertEqual(_metacritic_slugs("Pokémon Scarlet (Switch)"), ["pokemon-scarlet-switch", "pokemon-scarlet"])
        self.assertEqual(_metacritic_slugs("Star Wars Outlaws Gold Edition"), ["star-wars-outlaws-gold-edition", "star-wars-outlaws"])
        # A title that is only an edition's name is kept whole.
        self.assertEqual(_metacritic_slugs("Gold Edition"), ["gold-edition"])

    def test_reads_the_metascore(self):
        from backend.services.lookup_service import _metacritic_from_page

        ld = {"@type": "VideoGame", "name": "Saros", "aggregateRating": {"ratingValue": 87, "reviewCount": 140}}
        html = f'<html><script type="application/ld+json">{json.dumps(ld)}</script></html>'
        self.assertEqual(_metacritic_from_page(html), {"name": "Saros", "score": 87.0, "count": 140})
        # No Metascore yet (unreleased, or too few reviews).
        html = '<script type="application/ld+json">{"@type": "VideoGame", "name": "Saros"}</script>'
        self.assertEqual(_metacritic_from_page(html)["score"], None)
        self.assertIsNone(_metacritic_from_page("<html>not a game page</html>"))


class ScoreBackfillTest(unittest.TestCase):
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

    def _add(self, title: str, scores=None) -> int:
        r = self.client.post("/api/games", json={"title": title, "platform_id": 1})
        self.assertIn(r.status_code, (200, 201), r.text)
        game_id = r.json()["id"]
        if scores is not None:
            with self._db() as con:
                con.execute("UPDATE games SET scores = ? WHERE id = ?", (json.dumps(scores), game_id))
        return game_id

    def _scores(self, game_id: int):
        with self._db() as con:
            raw = con.execute("SELECT scores FROM games WHERE id = ?", (game_id,)).fetchone()[0]
        return json.loads(raw) if raw else None

    def test_fills_missing_scores_and_adds_metacritic(self):
        from backend import score_backfill

        never = self._add("Backfill Never Looked Up")
        old = self._add("Backfill Looked Up Before", {"rawg": 4.2, "opencritic": 84})
        done = self._add("Backfill Already Has It", {"metacritic": 90})
        unreachable = self._add("Backfill Metacritic Down")

        full = {"igdb_critics": 88.0, "metacritic": 85.0, "metacritic_checked": True, "retry": True}
        mc = {"metacritic": 75.0, "metacritic_url": "https://www.metacritic.com/game/x/", "metacritic_checked": True}

        async def fake_full(title, igdb_id=None, opencritic=True):
            self.assertFalse(opencritic)
            return {} if title == "Backfill Metacritic Down" else full

        with patch.object(score_backfill, "_PAUSE", 0), \
                patch.object(score_backfill, "lookup_scores", new=fake_full), \
                patch.object(score_backfill, "_metacritic_scores", new=AsyncMock(return_value=mc)) as metacritic:
            asyncio.run(score_backfill.fill_scores())

        self.assertEqual(self._scores(never), full)
        self.assertEqual(self._scores(old), {"rawg": 4.2, "opencritic": 84, **mc})
        self.assertEqual(self._scores(done), {"metacritic": 90})
        # Metacritic couldn't be reached: left alone, to try again on the next run.
        self.assertIsNone(self._scores(unreachable))
        asked = [call.args[0] for call in metacritic.call_args_list]
        self.assertIn("Backfill Looked Up Before", asked)
        self.assertNotIn("Backfill Already Has It", asked)

    def _wait_for_scores(self, game_id: int):
        for _ in range(50):
            scores = self._scores(game_id)
            if scores is not None:
                return scores
            time.sleep(0.05)
        return None

    def test_a_new_game_is_looked_up_straight_away(self):
        from backend import score_backfill

        found = {"metacritic": 87.0, "metacritic_checked": True, "retry": True}
        lookup = AsyncMock(return_value=found)
        with patch.object(score_backfill, "_enabled", return_value=True), \
                patch.object(score_backfill, "lookup_scores", new=lookup):
            game_id = self._add("Backfill Added Just Now")
            self.assertEqual(self._wait_for_scores(game_id), found)
            # Not for other kinds of item.
            r = self.client.post("/api/games", json={"title": "Backfill Figure", "platform_id": 1, "item_type": "figure"})
            figure = r.json()["id"]
            time.sleep(0.3)
        self.assertIsNone(self._scores(figure))
        self.assertEqual([c.args[0] for c in lookup.call_args_list], ["Backfill Added Just Now"])


if __name__ == "__main__":
    unittest.main()
