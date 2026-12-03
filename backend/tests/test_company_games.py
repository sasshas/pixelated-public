import unittest

from backend.services.company_games import _name_prefix, company_catalogue, company_key


# IGDB dates are seconds since 1970, and the catalogue keeps only the day: test dates must be days apart.
_DAY = 24 * 60 * 60


def _row(game_id, name, date=None, developer=False, publisher=False, **game):
    return {"developer": developer, "publisher": publisher,
            "game": {"id": game_id, "name": name, "first_release_date": date, **game}}


class CompanyKeyTest(unittest.TestCase):
    def test_punctuation_case_and_spaces_are_ignored(self):
        self.assertEqual(company_key("Travellers Tales"), company_key("Traveller's Tales"))
        self.assertEqual(company_key("Ubi Soft"), company_key("UBISOFT"))
        self.assertEqual(company_key("Eidos Montréal"), "eidosmontreal")

    def test_legal_endings_and_regional_arms_are_ignored(self):
        self.assertEqual(company_key("Nintendo of America, Inc."), "nintendo")
        self.assertEqual(company_key("Sucker Punch Productions, L.L.C."), "suckerpunchproductions")
        self.assertEqual(company_key("Capcom USA, Inc."), "capcom")

    def test_words_that_tell_companies_apart_are_kept(self):
        self.assertNotEqual(company_key("Epic Games"), company_key("Epic Entertainment"))
        self.assertEqual(company_key("Inc"), "inc")  # never the whole name

    def test_prefix_of_the_first_word(self):
        self.assertEqual(_name_prefix("Travellers Tales"), "Travel")
        self.assertEqual(_name_prefix("Sony Interactive"), "Sony")
        self.assertIsNone(_name_prefix("EA Games"))


class CompanyCatalogueTest(unittest.TestCase):
    def test_one_entry_per_game_with_both_roles(self):
        rows = [_row(1, "Alan Wake II", 1698019200, developer=True, cover={"image_id": "abc"},
                     platforms=[{"abbreviation": "PS5"}, {"name": "PC (Microsoft Windows)"}]),
                _row(1, "Alan Wake II", 1698019200, publisher=True)]
        self.assertEqual(company_catalogue(rows), [{
            "igdb_id": 1, "title": "Alan Wake II", "release_date": "2023-10-23",
            "cover_url": "https://images.igdb.com/igdb/image/upload/t_cover_big/abc.jpg",
            "platforms": ["PS5", "PC (Microsoft Windows)"], "roles": ["developer", "publisher"],
            "kind": "game", "editions": [],
        }])

    def test_editions_go_under_their_game_and_dlc_is_an_addon(self):
        rows = [_row(1, "Game", 1 * _DAY, developer=True),
                _row(2, "Game: DLC", 2 * _DAY, developer=True, parent_game=1),
                _row(3, "Game Deluxe Edition", 3 * _DAY, publisher=True, version_parent=1),
                _row(4, "Ported Game", 4 * _DAY)]
        games = company_catalogue(rows)
        self.assertEqual([(g["title"], g["kind"]) for g in games], [("Game: DLC", "addon"), ("Game", "game")])
        self.assertEqual(games[0]["parent_id"], 1)
        self.assertEqual(games[1]["editions"], [{"igdb_id": 3, "title": "Game Deluxe Edition"}])

    def test_an_edition_of_another_companys_game_is_a_game(self):
        rows = [_row(5, "Remaster Port", 100, publisher=True, version_parent=99)]
        self.assertEqual([(g["title"], g["kind"]) for g in company_catalogue(rows)], [("Remaster Port", "game")])

    def test_newest_first_and_undated_last(self):
        # Titles that sort the other way alphabetically, so only the dates can put them in this order.
        rows = [_row(1, "A Old", 1 * _DAY, developer=True), _row(2, "Upcoming", None, developer=True),
                _row(3, "B New", 2 * _DAY, publisher=True)]
        self.assertEqual([g["title"] for g in company_catalogue(rows)], ["B New", "A Old", "Upcoming"])


if __name__ == "__main__":
    unittest.main()
