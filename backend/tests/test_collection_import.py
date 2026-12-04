import io
import json
import sqlite3
import unittest
import zipfile

from fastapi.testclient import TestClient

from backend.collection_import import _console, items_from_csv, read_import_file


def _mgc_backup() -> dict:
    """A small made-up My Game Collection backup, shaped like the app's own."""
    return {
        "backup": {
            "Platform": [{"id": 1, "name": "Xbox One"}, {"id": 2, "name": "Nintendo Switch"}],
            "Genre": [{"id": 1, "name": "Shooter"}, {"id": 2, "name": "Adventure"}],
            "Developer": [{"id": 1, "name": "Test Studio"}],
            "Publisher": [{"id": 1, "name": "Test Publisher"}],
            "Label": [
                {"id": 1, "name": "Story Completed", "code": "CODE_FINISHED"},
                {"id": 2, "name": "Favorite", "code": "CODE_FAVORITE"},
                {"id": 3, "name": "Playing", "code": "CODE_PLAYING"},
            ],
            "Friend": [{"id": 1, "first_name": "Sam"}],
            "Game": [
                {
                    "id": 1, "name": "Import Test Alpha", "platform_id": 1, "igdb_id": 900001,
                    "created_on": "20180430_203922", "release_date": "20160405_100000",
                    "image_url_large": "https://images.igdb.com/igdb/image/upload/t_1080p_2x/abc123.png",
                    "description_short": "Short text.", "purchased_price": -1, "barcode": "123456",
                },
                {
                    "id": 2, "name": "Import Test Beta", "platform_id": 2, "igdb_id": 900002,
                    "image_url_large": "http://www.newsincyprus.com/upload/noimage.jpg",
                    "edition": "Digital", "collector_has_digital": True, "purchased_price": 59.95,
                },
                {"id": 3, "name": "Import Test Gamma", "platform_id": 1, "is_wishlist_item": True},
                {"id": 4, "name": "Import Test Alpha", "platform_id": 1, "igdb_id": 900001},
            ],
            "GameGenre": [{"game_id": 1, "genre_id": 1}, {"game_id": 1, "genre_id": 2}],
            "GameDeveloper": [{"game_id": 1, "developer_id": 1}],
            "GamePublisher": [{"game_id": 1, "publisher_id": 1}],
            "GameLabel": [{"game_id": 1, "label_id": 1}, {"game_id": 1, "label_id": 2}, {"game_id": 2, "label_id": 3}],
            "GameLoan": [
                {"game_id": 2, "friend_id": 1, "start_of_loan": "20190710_100000"},
                {"game_id": 1, "friend_id": 1, "start_of_loan": "20190801_000000", "end_of_loan": "20191110_000000"},
            ],
        }
    }


def _zipped(data: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("20261203_161938", json.dumps(data))
    return buf.getvalue()


class ReadImportFileTest(unittest.TestCase):
    def test_mgc_backup_zip(self):
        fmt, items, errors = read_import_file("20261203_161938.c", _zipped(_mgc_backup()))
        self.assertEqual(fmt, "My Game Collection backup")
        self.assertEqual(errors, [])
        self.assertEqual(len(items), 4)
        alpha, beta, gamma = items[0], items[1], items[2]
        self.assertEqual(alpha["platform"], "Xbox One")
        self.assertEqual(alpha["igdb_id"], 900001)
        self.assertEqual(alpha["release_date"], "2016-04-05")
        self.assertEqual(alpha["created_at"], "2018-04-30 20:39:22")
        self.assertEqual(alpha["cover_url"], "https://images.igdb.com/igdb/image/upload/t_cover_big/abc123.jpg")
        self.assertEqual(alpha["genre"], "Shooter, Adventure")
        self.assertEqual(alpha["developer"], "Test Studio")
        self.assertEqual(alpha["play_status"], "completed")
        self.assertIsNone(alpha["purchase_price"])
        self.assertEqual(alpha["notes"], "Favourite")  # the returned loan is not noted
        self.assertIsNone(beta["cover_url"])
        self.assertEqual(beta["play_status"], "playing")
        self.assertEqual(beta["purchase_price"], 59.95)
        self.assertEqual(beta["notes"], "Digital copy\nLent to Sam since 2019-07-10")
        self.assertEqual(gamma["is_wishlist"], 1)

    def test_mgc_backup_plain_json(self):
        fmt, items, _ = read_import_file("backup.json", json.dumps(_mgc_backup()).encode())
        self.assertEqual(fmt, "My Game Collection backup")
        self.assertEqual(len(items), 4)

    def test_csv_from_own_export_and_clz(self):
        own = "Title,Platform,Type,Purchase Price,Current Value,Wishlist\nHalo,Xbox,game,$12.50,\"1,234.50\",0\n"
        item = read_import_file("export.csv", own.encode())[1][0]
        self.assertEqual((item["title"], item["platform"]), ("Halo", "Xbox"))
        self.assertEqual((item["purchase_price"], item["current_value"]), (12.5, 1234.5))
        clz = "﻿title,platform_id,purchase_price,Release Date,Collection Status\nZelda,Wii U,\"€12,50\",\"Mar 3, 2017\",Wish List\n"
        item = read_import_file("clz.csv", clz.encode("utf-8"))[1][0]
        self.assertEqual(item["purchase_price"], 12.5)
        self.assertEqual(item["release_date"], "2017-03-03")
        self.assertEqual(item["is_wishlist"], 1)

    def test_csv_rows_without_title_are_reported(self):
        items, errors = items_from_csv("Title,Platform\n,PS4\n# comment,\nOk,PS4\n")
        self.assertEqual([i["title"] for i in items], ["Ok"])
        self.assertEqual(errors, ["Line 2: no title"])

    def test_unknown_files_are_refused(self):
        from backend.collection_import import ImportFormatError

        for content in (b"", b'{"not": "a backup"}', b"Platform\nPS4\n", b"PK\x03\x04broken"):
            with self.assertRaises(ImportFormatError):
                read_import_file("x", content)

    def test_platform_names_mean_the_same_console(self):
        self.assertEqual(_console("PS4"), _console("PlayStation 4"))
        self.assertEqual(_console("Xbox Series X|S"), _console("Xbox Series"))
        self.assertNotEqual(_console("Xbox 360"), _console("Xbox One"))
        self.assertEqual(_console("Nintendo Switch"), "switch")
        self.assertEqual(_console("Switch 2"), "switch-2")


class ImportRouteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from backend.main import app

        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def _rows(self, title):
        import os

        path = os.environ["DATABASE_URL"].replace("sqlite:///", "", 1)
        with sqlite3.connect(path) as con:
            con.row_factory = sqlite3.Row
            return con.execute(
                "SELECT g.*, p.name AS platform_name FROM games g LEFT JOIN platforms p ON p.id = g.platform_id "
                "WHERE g.title = ?",
                (title,),
            ).fetchall()

    def test_import_backup_twice(self):
        files = {"file": ("20261203_161938.c", _zipped(_mgc_backup()), "application/octet-stream")}
        first = self.client.post("/api/import", files=files)
        self.assertEqual(first.status_code, 200, first.text)
        body = first.json()
        self.assertEqual(body["format"], "My Game Collection backup")
        self.assertEqual(body["imported"], 4, body)  # both copies of Alpha listed in the file come in
        alpha = self._rows("Import Test Alpha")
        self.assertEqual(len(alpha), 2)
        self.assertEqual(alpha[0]["platform_name"], "Xbox One")
        self.assertEqual(alpha[0]["play_status"], "completed")
        self.assertEqual(alpha[0]["created_at"], "2018-04-30 20:39:22")

        again = self.client.post("/api/import", files=files).json()
        self.assertEqual((again["imported"], again["skipped_duplicates"]), (0, 4))

    def test_bad_file_is_a_400(self):
        res = self.client.post("/api/import", files={"file": ("x.json", b'{"a": 1}', "application/json")})
        self.assertEqual(res.status_code, 400)
        self.assertIn("not a collection", res.json()["detail"]["message"])


if __name__ == "__main__":
    unittest.main()
