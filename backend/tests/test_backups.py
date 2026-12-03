import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


class BackupsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.main import app

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def _db_path(self):
        from backend import backups

        return backups.live_db_path()

    def _count_titled(self, title):
        with sqlite3.connect(self._db_path()) as con:
            return con.execute("SELECT COUNT(*) FROM games WHERE title = ?", (title,)).fetchone()[0]

    def test_backup_now_lists_downloads_and_deletes(self):
        res = self.client.post("/api/backups")
        self.assertEqual(res.status_code, 200, res.text)
        name = res.json()["name"]
        self.assertTrue(name.startswith("collectabase-") and name.endswith("-manual.db"))

        state = self.client.get("/api/backups").json()
        self.assertIn(name, [b["name"] for b in state["backups"]])
        self.assertEqual(state["settings"], {"auto": True, "frequency": "daily"})

        dl = self.client.get(f"/api/backups/{name}/download")
        self.assertEqual(dl.status_code, 200)
        self.assertTrue(dl.content.startswith(b"SQLite format 3"))

        self.assertEqual(self.client.delete(f"/api/backups/{name}").status_code, 200)
        self.assertNotIn(name, [b["name"] for b in self.client.get("/api/backups").json()["backups"]])

    def test_only_backup_file_names_are_accepted(self):
        self.assertEqual(self.client.get("/api/backups/..%2Fgames.db/download").status_code, 404)
        self.assertEqual(self.client.delete("/api/backups/games.db").status_code, 400)
        self.assertEqual(self.client.post("/api/backups/collectabase-20000101T000000Z-manual.db/restore").status_code, 404)

    def test_settings_are_saved(self):
        state = self.client.post("/api/backups/settings", json={"auto": False, "frequency": "weekly"}).json()
        self.assertEqual(state["settings"], {"auto": False, "frequency": "weekly"})
        state = self.client.post("/api/backups/settings", json={"auto": True, "frequency": "daily"}).json()
        self.assertEqual(state["settings"], {"auto": True, "frequency": "daily"})
        self.assertEqual(self.client.post("/api/backups/settings", json={"frequency": "hourly"}).status_code, 422)

    def test_restore_brings_back_the_old_data_and_saves_the_current_first(self):
        with sqlite3.connect(self._db_path()) as con:
            platform_id = con.execute("SELECT id FROM platforms LIMIT 1").fetchone()[0]
        created = self.client.post("/api/games", json={"title": "Backup Test Game", "platform_id": platform_id})
        self.assertIn(created.status_code, (200, 201), created.text)
        name = self.client.post("/api/backups").json()["name"]

        with sqlite3.connect(self._db_path()) as con:
            con.execute("DELETE FROM games WHERE title = 'Backup Test Game'")
        self.assertEqual(self._count_titled("Backup Test Game"), 0)

        res = self.client.post(f"/api/backups/{name}/restore")
        self.assertEqual(res.status_code, 200, res.text)
        self.assertTrue(res.json()["safety"]["name"].endswith("-before-restore.db"))
        self.assertEqual(self._count_titled("Backup Test Game"), 1)
        # The app's own connections see the restored data too.
        titles = [g["title"] for g in self.client.get("/api/games").json()]
        self.assertIn("Backup Test Game", titles)

    def test_old_automatic_backups_are_thinned_out(self):
        from backend.backups import backups_to_prune

        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        autos = [
            {"name": f"auto{i}", "kind": "auto", "created_at": (start - timedelta(days=i)).strftime("%Y-%m-%dT%H:%M:%SZ")}
            for i in range(40)
        ]
        manuals = [{"name": f"manual{i}", "kind": "manual", "created_at": "2025-01-01T00:00:00Z"} for i in range(12)]
        drop = set(backups_to_prune(autos + manuals))
        kept_autos = [b for b in autos if b["name"] not in drop]
        self.assertEqual(len(kept_autos), 7 + 4)
        self.assertEqual({b["name"] for b in manuals} & drop, {"manual10", "manual11"})

    def test_automatic_backup_runs_only_when_due(self):
        from backend import backups

        made = backups.run_scheduled_backup()
        self.assertIsNotNone(made)
        self.assertIsNone(backups.run_scheduled_backup())
        later = datetime.now(timezone.utc) + timedelta(days=1)
        again = backups.run_scheduled_backup(now=later)
        self.assertIsNotNone(again)


if __name__ == "__main__":
    unittest.main()
