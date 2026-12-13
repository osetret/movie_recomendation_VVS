import unittest

from recommendations.recommender import build_taste_from_ratings, find_similar_films, recommend

class Tests(unittest.TestCase):
    def setUp(self):
        self.comedy = {
            'id': 1,
            'title': 'комедия',
            'genres': ['comedy'],
            'moods': ['funny'],
        }
        self.drama = {
            'id': 2,
            'title': 'драма',
            'genres': ['drama'],
            'moods': [],
        }
        self.films = [self.comedy, self.drama]
        self.films_by_id = {film['id']: film for film in self.films}

    def test_unknown_rating(self):
        profile = build_taste_from_ratings({1: 5, 2: 3, 999: 1}, self.films_by_id)
        self.assertEqual(profile, {'comedy': 1, 'drama': -1})

    def test_only_unknown_rating(self):
        profile = build_taste_from_ratings({999: 5}, self.films_by_id)
        self.assertEqual(profile, {})

    def test_group_without_matches(self):
        results = recommend(self.films, {"Аня": ["western"]}, {}, [])
        self.assertEqual(results, [])

    def test_group_without_preferences(self):
        results = recommend(self.films, {"Аня": []}, {}, [])
        self.assertEqual(results, [])

    def test_group_mood_only(self):
        results = recommend(self.films, {"Аня": []}, {}, ["funny"])
        self.assertEqual([result["film"]["id"] for result in results], [1])

    def test_group_genres_when_ratings_unusable(self):
        results = recommend(
            self.films, {"Аня": ["comedy"]}, {"Аня": {999: 5}}, []
        )
        self.assertEqual([result["film"]["id"] for result in results], [1])

    def test_group_least_satisfied(self):
        compromise = {
            "id": 3,
            "title": "Драмеди",
            "genres": ["comedy", "drama"],
            "moods": [],
        }
        results = recommend(
            [self.comedy, self.drama, compromise],
            {"Аня": ["comedy"], "Борис": ["drama"]},
            {},
            ["funny"],
        )
        self.assertEqual(results[0]["film"]["id"], 3)

    def test_exclude_the_original(self):
        other_comedy = {**self.comedy, "id": 3, "title": "Другая комедия"}
        results = find_similar_films(self.comedy, [*self.films, other_comedy])
        self.assertEqual([result["film"]["id"] for result in results], [3])
