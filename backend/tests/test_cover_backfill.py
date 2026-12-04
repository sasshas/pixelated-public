import asyncio
import os
import sqlite3
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient


class CoverBackfillTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.main import app

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def _db(self):
        con = sqlite3.connect(os.environ["DATABASE_URL"].replace("sqlite:///", "", 1))
        con.row_factory = sqlite3.Row
        return con

    def _add(self, title, cover_url):
        with self._db() as con:
            gid = con.execute("INSERT INTO games (title, cover_url) VALUES (?, ?)", (title, cover_url)).lastrowid
            con.execute("INSERT INTO item_images (game_id, image_url, is_primary) VALUES (?, ?, 1)", (gid, cover_url))
            return gid

    def _cover(self, gid):
        with self._db() as con:
            game = con.execute("SELECT cover_url FROM games WHERE id = ?", (gid,)).fetchone()["cover_url"]
            image = con.execute("SELECT image_url FROM item_images WHERE game_id = ?", (gid,)).fetchone()["image_url"]
            return game, image

    def test_remote_covers_are_downloaded_and_failures_kept(self):
        from backend import cover_backfill

        ok = self._add("Cover Test OK", "https://images.igdb.com/igdb/image/upload/t_cover_big/ok.jpg")
        bad = self._add("Cover Test Bad", "https://example.invalid/missing.jpg")
        local = self._add("Cover Test Local", "/uploads/already.jpg")

        async def fake_cache(url):
            return "/uploads/ok-local.jpg" if url.endswith("/ok.jpg") else url

        with patch.object(cover_backfill, "cache_remote_cover", fake_cache), patch.object(cover_backfill, "_PAUSE", 0):
            saved = asyncio.run(cover_backfill.fill_covers())
            self.assertEqual(saved, 1)
            self.assertEqual(self._cover(ok), ("/uploads/ok-local.jpg", "/uploads/ok-local.jpg"))
            self.assertEqual(self._cover(bad)[0], "https://example.invalid/missing.jpg")
            self.assertEqual(self._cover(local)[0], "/uploads/already.jpg")
            # The link that failed isn't tried again until the app restarts.
            self.assertNotIn(bad, [g["id"] for g in cover_backfill._games_to_fill()])

    def test_a_cover_changed_meanwhile_is_kept(self):
        from backend import cover_backfill

        gid = self._add("Cover Test Changed", "https://images.igdb.com/igdb/image/upload/t_cover_big/old.jpg")
        with self._db() as con:
            con.execute("UPDATE games SET cover_url = '/uploads/picked.jpg' WHERE id = ?", (gid,))
        self.assertFalse(
            cover_backfill._save(gid, "https://images.igdb.com/igdb/image/upload/t_cover_big/old.jpg", "/uploads/x.jpg")
        )
        self.assertEqual(self._cover(gid)[0], "/uploads/picked.jpg")


if __name__ == "__main__":
    unittest.main()
