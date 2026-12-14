"""Unit tests for the Washington Square place catalog."""

import unittest

from web_app.catalog_review import (
    check_categories,
    check_distances,
    check_duplicate_coordinates,
    check_duplicate_names,
    check_visit_times,
    distance_from_park,
    get_catalog_summary,
    review_places,
)
from web_app.planner_client import WASHINGTON_SQUARE


class CatalogReviewTests(unittest.TestCase):

    def setUp(self):
        self.places = [
            {
                "id": "arch",
                "name": "Washington Square Arch",
                "category": "park",
                "coordinates": [40.73124, -73.99710],
                "cost_cents": 0,
                "visit_minutes": 8,
            },
            {
                "id": "bookstore",
                "name": "Three Lives & Company",
                "category": "books",
                "coordinates": [40.73436, -74.00153],
                "cost_cents": 0,
                "visit_minutes": 20,
            },
            {
                "id": "coffee",
                "name": "Coffee Shop",
                "category": "coffee",
                "coordinates": [40.73032, -74.00036],
                "cost_cents": 500,
                "visit_minutes": 15,
            },
            {
                "id": "garden",
                "name": "Jefferson Market Garden",
                "category": "outdoors",
                "coordinates": [40.73443, -73.99950],
                "cost_cents": 0,
                "visit_minutes": 5,
            },
        ]

    def test_valid_catalog(self):
        issues = review_places(self.places)
        self.assertEqual(issues, [])

    def test_unique_place_names(self):
        result = check_duplicate_names(self.places)
        self.assertEqual(result, [])

    def test_duplicate_place_names(self):
        self.places[1]["name"] = self.places[0]["name"]
        issues = check_duplicate_names(self.places)

        self.assertEqual(len(issues), 1)
        self.assertIn("bookstore", issues[0])
        self.assertIn("arch", issues[0])

    def test_duplicate_names_ignore_case(self):
        self.places[1]["name"] = "WASHINGTON SQUARE ARCH"
        issues = check_duplicate_names(self.places)

        self.assertEqual(len(issues), 1)

    def test_duplicate_names_ignore_extra_spaces(self):
        self.places[1]["name"] = "  Washington   Square Arch  "
        issues = check_duplicate_names(self.places)

        self.assertEqual(len(issues), 1)

    def test_duplicate_coordinates(self):
        self.places[2]["coordinates"] = self.places[0]["coordinates"]
        issues = check_duplicate_coordinates(self.places)

        self.assertEqual(len(issues), 1)
        self.assertIn("coffee", issues[0])
        self.assertIn("arch", issues[0])

    def test_different_coordinates(self):
        issues = check_duplicate_coordinates(self.places)
        self.assertEqual(issues, [])

    def test_valid_categories(self):
        issues = check_categories(self.places)
        self.assertEqual(issues, [])

    def test_unknown_category(self):
        self.places[2]["category"] = "shopping"
        issues = check_categories(self.places)

        self.assertTrue(
            any("unknown category" in issue for issue in issues)
        )

    def test_missing_category(self):
        self.places.pop()
        issues = check_categories(self.places)

        self.assertIn("No places found for outdoors.", issues)

    def test_empty_category_list(self):
        issues = check_categories([])
        self.assertEqual(len(issues), 4)

    def test_distance_from_same_location(self):
        distance = distance_from_park(WASHINGTON_SQUARE)
        self.assertEqual(distance, 0)

    def test_distance_to_nearby_location(self):
        distance = distance_from_park(self.places[0]["coordinates"])

        self.assertGreater(distance, 0)
        self.assertLess(distance, 100)

    def test_distance_to_far_location(self):
        times_square = [40.7580, -73.9855]
        distance = distance_from_park(times_square)

        self.assertGreater(distance, 3000)
        self.assertLess(distance, 3500)

    def test_location_outside_walking_area(self):
        self.places[0]["coordinates"] = [40.7580, -73.9855]
        issues = check_distances(self.places)

        self.assertEqual(len(issues), 1)
        self.assertIn("Washington Square Arch", issues[0])

    def test_swapped_coordinates(self):
        self.places[0]["coordinates"] = [-73.99710, 40.73124]
        issues = check_distances(self.places)

        self.assertEqual(len(issues), 1)

    def test_zero_visit_time(self):
        self.places[1]["visit_minutes"] = 0
        issues = check_visit_times(self.places)

        self.assertEqual(len(issues), 1)
        self.assertIn("Three Lives & Company", issues[0])

    def test_negative_visit_time(self):
        self.places[2]["visit_minutes"] = -10
        issues = check_visit_times(self.places)

        self.assertEqual(len(issues), 1)

    def test_positive_visit_times(self):
        issues = check_visit_times(self.places)
        self.assertEqual(issues, [])

    def test_catalog_summary(self):
        summary = get_catalog_summary(self.places)

        self.assertEqual(summary["total_places"], 4)
        self.assertEqual(summary["free_places"], 3)
        self.assertEqual(summary["paid_places"], 1)
        self.assertEqual(summary["average_cost_cents"], 125)
        self.assertEqual(summary["average_visit_minutes"], 12)

    def test_category_counts(self):
        summary = get_catalog_summary(self.places)

        expected = {
            "park": 1,
            "books": 1,
            "coffee": 1,
            "outdoors": 1,
        }

        self.assertEqual(summary["categories"], expected)

    def test_empty_catalog_summary(self):
        summary = get_catalog_summary([])

        self.assertEqual(summary["total_places"], 0)
        self.assertEqual(summary["free_places"], 0)
        self.assertEqual(summary["paid_places"], 0)
        self.assertEqual(summary["average_cost_cents"], 0)
        self.assertEqual(summary["average_visit_minutes"], 0)
        self.assertEqual(summary["categories"], {})

    def test_all_places_are_free(self):
        for place in self.places:
            place["cost_cents"] = 0

        summary = get_catalog_summary(self.places)

        self.assertEqual(summary["free_places"], 4)
        self.assertEqual(summary["paid_places"], 0)
        self.assertEqual(summary["average_cost_cents"], 0)

    def test_multiple_issues_in_one_catalog(self):
        self.places[1]["name"] = self.places[0]["name"]
        self.places[2]["visit_minutes"] = 0
        self.places[3]["coordinates"] = [40.7580, -73.9855]

        issues = review_places(self.places)

        self.assertEqual(len(issues), 3)


if __name__ == "__main__":
    unittest.main()
