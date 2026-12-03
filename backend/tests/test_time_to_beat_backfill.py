import asyncio
import json
import os
import sqlite3
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class TimeToBeatBackfillTest(unittest.TestCase):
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
        raw = self.client.get(f"/api/games/{game_id}").json().get("time_to_beat")
        return None if raw is None else json.loads(raw)

    def test_backfill(self):
        from backend import time_to_beat_backfill as backfill

        found = self._add("TTB Found", igdb_id=55)
        none = self._add("TTB None Anywhere")
        kept = self._add("TTB Kept")
        with self._db() as con:
            con.execute("UPDATE games SET time_to_beat = ? WHERE id = ?", (json.dumps({"main": 3}), kept))
            # Other games from earlier tests aren't part of this one.
            con.execute("UPDATE games SET time_to_beat = '{}' WHERE time_to_beat IS NULL AND id NOT IN (?, ?)",
                        (found, none))
        try:
            async def lookup(title, igdb_id=None):
                return {"main": 15.0, "extra": 24.5, "igdb_id": igdb_id} if igdb_id else {}

            mock = AsyncMock(side_effect=lookup)
            with patch.object(backfill, "lookup_time_to_beat", new=mock), patch.object(backfill, "_PAUSE", 0):
                saved = asyncio.run(backfill.fill_time_to_beat())
            self.assertEqual(saved, 2)
            self.assertEqual(self._saved(found), {"main": 15.0, "extra": 24.5, "igdb_id": 55})
            self.assertEqual(self._saved(none), {})  # nothing anywhere: not asked about again
            self.assertEqual(self._saved(kept), {"main": 3})
            self.assertEqual(mock.await_count, 2)

            # Lookups that can't reach anything leave the times unknown, to be tried on the next run, and a run of
            # them stops the pass.
            with self._db() as con:
                con.execute("UPDATE games SET time_to_beat = NULL WHERE id IN (?, ?)", (found, none))
            failing = AsyncMock(return_value=None)
            with patch.object(backfill, "lookup_time_to_beat", new=failing), patch.object(backfill, "_PAUSE", 0), \
                    patch.object(backfill, "_GIVE_UP_AFTER", 1):
                self.assertEqual(asyncio.run(backfill.fill_time_to_beat()), 0)
            self.assertEqual(failing.await_count, 1)
            self.assertIsNone(self._saved(found))
            self.assertIsNone(self._saved(none))
        finally:
            for game_id in (found, none, kept):
                self.client.delete(f"/api/games/{game_id}")


if __name__ == "__main__":
    unittest.main()
