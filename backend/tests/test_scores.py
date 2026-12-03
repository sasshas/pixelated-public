import unittest

from backend.services.lookup_service import _pick_match, _review_score, _trailer_rank, _trending_rail


class TrailerRankTest(unittest.TestCase):
    def test_trailers_before_teasers_before_other_videos(self):
        names = ["Gameplay Walkthrough", "Teaser Trailer", "Story Trailer", "Launch Trailer"]
        self.assertEqual(sorted(names, key=_trailer_rank), ["Launch Trailer", "Story Trailer", "Teaser Trailer", "Gameplay Walkthrough"])


class ReviewScoreTest(unittest.TestCase):
    def test_score_on_the_outlets_own_scale(self):
        review = {"score": 9, "npScore": 90, "ScoreFormat": {"base": 10}, "externalUrl": "https://ign.com/x"}
        self.assertEqual(_review_score(review), {"score": 9.0, "out_of": 10.0, "url": "https://ign.com/x"})

    def test_score_out_of_100_is_scaled_to_the_outlets_scale(self):
        self.assertEqual(_review_score({"score": 80, "ScoreFormat": {"base": 10}}), {"score": 8.0, "out_of": 10.0})

    def test_no_scale_falls_back_to_the_0_to_100_score(self):
        self.assertEqual(_review_score({"score": 4, "npScore": 80, "ScoreFormat": {}}), {"score": 80.0, "out_of": 100})

    def test_unscored_review(self):
        self.assertIsNone(_review_score({"score": None, "ScoreFormat": {"base": 10}}))


class PickMatchTest(unittest.TestCase):
    def test_exact_title_beats_an_earlier_similar_one(self):
        results = [{"name": "Elden Ring Nightreign"}, {"name": "ELDEN RING"}]
        self.assertEqual(_pick_match(results, "Elden Ring", "name"), {"name": "ELDEN RING"})

    def test_a_different_game_is_not_used(self):
        self.assertIsNone(_pick_match([{"name": "Halo 3"}], "Halo 2", "name"))


class TrendingRailTest(unittest.TestCase):
    def test_game_as_home_shows_it(self):
        game = {"id": 7, "name": "Hades II", "first_release_date": 1758153600, "summary": "Into the dark.",
                "total_rating": 91.6, "cover": {"image_id": "cov"}, "artworks": [{"image_id": "art"}],
                "platforms": [{"abbreviation": "Switch"}, {"name": "PC (Microsoft Windows)"}], "genres": [{"name": "RPG"}]}
        self.assertEqual(_trending_rail([game]), [{
            "igdb_id": 7, "title": "Hades II", "release_date": "2025-09-18", "summary": "Into the dark.",
            "cover_url": "https://images.igdb.com/igdb/image/upload/t_cover_big/cov.jpg",
            "backdrop_url": "https://images.igdb.com/igdb/image/upload/t_1080p/art.jpg",
            "platforms": ["Switch", "PC (Microsoft Windows)"], "genres": ["RPG"], "rating": 92,
        }])

    def test_no_cover_editions_and_repeats_are_left_out(self):
        cover = {"image_id": "c"}
        games = [{"id": 1, "name": "No cover"}, {"id": 2, "name": "Deluxe", "cover": cover, "version_parent": 9},
                 {"id": 3, "name": "Game", "cover": cover}, {"id": 3, "name": "Game", "cover": cover}]
        self.assertEqual([g["title"] for g in _trending_rail(games)], ["Game"])

    def test_screenshot_when_there_is_no_artwork(self):
        game = {"id": 1, "name": "G", "cover": {"image_id": "c"}, "screenshots": [{"image_id": "s"}]}
        self.assertTrue(_trending_rail([game])[0]["backdrop_url"].endswith("/s.jpg"))


if __name__ == "__main__":
    unittest.main()
