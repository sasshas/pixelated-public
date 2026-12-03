import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from backend.services import lookup_service
from backend.services.lookup_service import (
    _gametdb_folders,
    _gametdb_matches,
    _igdb_lookup_result,
    _parse_gametdb_list,
    gametdb_system,
    lookup_combined_title,
)


class CombinedLookupTest(unittest.TestCase):
    def test_igdb_answers_alone_when_it_has_results(self):
        igdb = {"results": [{"source": "igdb", "title": "Halo"}], "error": None}
        rawg = AsyncMock(return_value={"results": [{"source": "rawg", "title": "Halo"}], "error": None})
        with patch.object(lookup_service, "lookup_igdb_title", new=AsyncMock(return_value=igdb)), \
                patch.object(lookup_service, "lookup_rawg_title", new=rawg):
            found = asyncio.run(lookup_combined_title("Halo"))
        self.assertEqual([r["source"] for r in found["results"]], ["igdb"])
        self.assertEqual(found["source"], "igdb")
        rawg.assert_not_called()

    def test_rawg_is_the_fallback_when_igdb_has_nothing(self):
        igdb = {"results": [], "error": "igdb_not_configured"}
        rawg = {"results": [{"source": "rawg", "title": "Halo"}], "error": None}
        with patch.object(lookup_service, "lookup_igdb_title", new=AsyncMock(return_value=igdb)), \
                patch.object(lookup_service, "lookup_rawg_title", new=AsyncMock(return_value=rawg)):
            found = asyncio.run(lookup_combined_title("Halo"))
        self.assertEqual(found["source"], "rawg")
        self.assertEqual(found["errors"], {"igdb": "igdb_not_configured", "rawg": None})


class IgdbResultTest(unittest.TestCase):
    def test_platforms_cover_and_companies(self):
        result = _igdb_lookup_result({
            "id": 7, "name": "Mario Kart Wii", "first_release_date": 1207785600, "cover": {"image_id": "co1"},
            "platforms": [{"name": "Wii", "abbreviation": "Wii"}, {"name": "Nintendo DS"}],
            "involved_companies": [{"company": {"name": "Nintendo EAD"}, "developer": True},
                                   {"company": {"name": "Nintendo"}, "publisher": True}],
        })
        self.assertEqual(result["cover_url"], "https://images.igdb.com/igdb/image/upload/t_cover_big/co1.jpg")
        self.assertEqual(result["platforms"], ["Wii", "Nintendo DS"])
        self.assertEqual(result["platform_list"][1], {"name": "Nintendo DS", "abbr": "Nintendo DS"})
        self.assertEqual((result["developer"], result["publisher"]), ("Nintendo EAD", "Nintendo"))
        self.assertEqual(result["release_date"], "2008-04-10")


class GameTdbTest(unittest.TestCase):
    ROWS = _parse_gametdb_list(
        "TITLES = https://www.gametdb.com (type: Wii language: EN)\n"
        "RMCE01 = Mario Kart Wii\nRMCP01 = Mario Kart Wii\nCCPE01 = Mario Kart Wii Custom\n"
        "GALE01 = Super Smash Bros. Melee\nbroken line\n"
    )

    def test_platform_names(self):
        names = {"Wii": "wii", "Wii U": "wiiu", "Nintendo GameCube": "gamecube", "Nintendo 3DS": "3ds",
                 "Nintendo DS": "ds", "Nintendo Switch": "switch", "Nintendo Switch 2": None,
                 "PlayStation 3": "ps3", "PlayStation 4": None, "Xbox": None}
        self.assertEqual({n: gametdb_system(n) for n in names}, names)

    def test_list_parsing_skips_the_header_and_bad_lines(self):
        self.assertEqual(len(self.ROWS), 4)

    def test_exact_titles_only_and_gamecube_kept_apart_from_wii(self):
        self.assertEqual(_gametdb_matches(self.ROWS, "mario kart wii", "wii"), ["RMCE01", "RMCP01"])
        self.assertEqual(_gametdb_matches(self.ROWS, "Super Smash Bros Melee", "wii"), [])
        self.assertEqual(_gametdb_matches(self.ROWS, "Super Smash Bros Melee", "gamecube"), ["GALE01"])

    def test_region_folders_from_the_id(self):
        self.assertEqual(_gametdb_folders("wii", "RMCP01"), ("AU", "EN"))
        self.assertEqual(_gametdb_folders("ds", "AMCE"), ("US",))
        self.assertEqual(_gametdb_folders("ps3", "BLJM60001"), ("JA",))
        self.assertEqual(_gametdb_folders("switch", "AABPA"), ("AU", "EN", "US", "JA"))

    def test_unsupported_platform_needs_no_request(self):
        found = asyncio.run(lookup_service.lookup_box_scans("Halo", "Xbox"))
        self.assertEqual(found, {"system": None, "scans": [], "error": "unsupported_platform"})


if __name__ == "__main__":
    unittest.main()
