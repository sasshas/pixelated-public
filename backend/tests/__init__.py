"""The tests get a database and uploads folder of their own, in a new temporary folder, so running them never touches
the app's own data.

This is set here, before any test module imports the backend: the database connection is made when the backend is
first imported, so setting it later (in a test's setUpClass) is too late once another test module has imported it."""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="pixelated_test_"))
(_tmp / "uploads").mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'games.db').as_posix()}"
os.environ["UPLOADS_DIR"] = (_tmp / "uploads").as_posix()
# No background score lookups (they would reach Metacritic, IGDB and RAWG) while the tests run.
os.environ["SCORE_BACKFILL"] = "0"
os.environ["PLAY_MODES_BACKFILL"] = "0"
os.environ["TIME_TO_BEAT_BACKFILL"] = "0"
os.environ["COVER_BACKFILL"] = "0"
# No automatic backups on a timer either; the backup tests make theirs directly.
os.environ["AUTO_BACKUP_SCHEDULER"] = "0"
