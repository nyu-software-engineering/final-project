"""Unit tests for walking route reviews."""

import unittest
from copy import deepcopy

from web_app.route_review import (
    calculate_route_cost,
    calculate_total_time,
    calculate_visit_time,
    calculate_walking_time,
    check_budget_limit,
    check_long_walks,
    check_repeated_stops,
    check_required_stop,
    check_route_totals,
    check_stop_count,
    check_time_buffer,
    check_time_limit,
    get_longest_walk,
    get_route_summary,
    get_stop_ids,
    get_stop_names,
    get_walking_percentage,
    review_route,
)


class RouteReviewTests(unittest.TestCase):

    def setUp(self):
        self.route = {
            "stops": [
                {
                    "place": {
                        "id": "arch",
                        "name": "Washington Square Arch",
                        "cost_cents": 0,
                        "visit_minutes": 10,
                    },
                    "walk_minutes": 2,
                },
                {
                    "place": {
                        "id": "bookstore",
                        "name": "Three Lives & Company",
                        "cost_cents": 0,
                        "visit_minutes": 20,
                    },
                    "walk_minutes": 5,
                },
                {
                    "place": {
                        "id": "coffee",
                        "name": "Coffee Shop",
                        "cost_cents": 750,
                        "visit_minutes": 15,
                    },
                    "walk_minutes": 3,
                },
            ],
            "total_minutes": 55,
            "total_cost_cents": 750,
        }

    def test_stop_ids_in_order(self):
        result = get_stop_ids(self.route)

        self.assertEqual(
            result,
            ["arch", "bookstore", "coffee"],
        )

    def test_stop_names_in_order(self):
        result = get_stop_names(self.route)

        self.assertEqual(
            result,
            [
                "Washington Square Arch",
                "Three Lives & Company",
                "Coffee Shop",
            ],
        )

    def test_total_walking_time(self):
        self.assertEqual(
            calculate_walking_time(self.route), 10
        )

    def test_total_visit_time(self):
        self.assertEqual(
            calculate_visit_time(self.route), 45
        )

    def test_total_route_time(self):
        self.assertEqual(
            calculate_total_time(self.route), 55
        )

    def test_total_route_cost(self):
        self.assertEqual(
            calculate_route_cost(self.route), 750
        )

    def test_longest_walking_segment(self):
        self.assertEqual(get_longest_walk(self.route), 5)

    def test_walking_percentage(self):
        percentage = get_walking_percentage(self.route)
        self.assertEqual(percentage, 18.2)

    def test_empty_route_walking_time(self):
        empty = {"stops": []}

        self.assertEqual(calculate_walking_time(empty), 0)
        self.assertEqual(calculate_visit_time(empty), 0)
        self.assertEqual(calculate_route_cost(empty), 0)
        self.assertEqual(get_longest_walk(empty), 0)
        self.assertEqual(get_walking_percentage(empty), 0)

    def test_three_stops_are_allowed(self):
        self.assertEqual(check_stop_count(self.route), [])

    def test_four_stops_are_allowed(self):
        extra = {
            "place": {
                "id": "garden",
                "name": "Garden",
                "cost_cents": 0,
                "visit_minutes": 10,
            },
            "walk_minutes": 3,
        }

        self.route["stops"].append(extra)

        self.assertEqual(check_stop_count(self.route), [])

    def test_too_few_stops(self):
        self.route["stops"].pop()
        issues = check_stop_count(self.route)

        self.assertEqual(len(issues), 1)
        self.assertIn("fewer", issues[0])

    def test_too_many_stops(self):
        self.route["stops"] *= 2
        issues = check_stop_count(self.route)

        self.assertEqual(len(issues), 1)
        self.assertIn("more than four", issues[0])

    def test_no_duplicate_stops(self):
        self.assertEqual(check_repeated_stops(self.route), [])

    def test_duplicate_stop(self):
        first = deepcopy(self.route["stops"][0])
        self.route["stops"].append(first)

        issues = check_repeated_stops(self.route)

        self.assertEqual(len(issues), 1)
        self.assertIn("Washington Square Arch", issues[0])

    def test_repeated_stop_reported_once(self):
        first = deepcopy(self.route["stops"][0])

        self.route["stops"].extend([first, first])

        issues = check_repeated_stops(self.route)

        self.assertEqual(len(issues), 1)

    def test_route_within_time_limit(self):
        self.assertEqual(
            check_time_limit(self.route, 90), []
        )

    def test_exact_time_limit(self):
        self.assertEqual(
            check_time_limit(self.route, 55), []
        )

    def test_route_exceeds_time_limit(self):
        issues = check_time_limit(self.route, 45)

        self.assertEqual(len(issues), 1)
        self.assertIn("10 minutes", issues[0])

    def test_route_within_budget(self):
        self.assertEqual(
            check_budget_limit(self.route, 1500), []
        )

    def test_exact_budget_limit(self):
        self.assertEqual(
            check_budget_limit(self.route, 750), []
        )

    def test_reduced_budget(self):
        issues = check_budget_limit(self.route, 500)

        self.assertEqual(len(issues), 1)
        self.assertIn("$2.50", issues[0])

    def test_zero_budget_with_free_stops(self):
        for stop in self.route["stops"]:
            stop["place"]["cost_cents"] = 0

        self.assertEqual(check_budget_limit(self.route, 0), [])

    def test_required_bookstore_is_present(self):
        issues = check_required_stop(
            self.route,
            "bookstore",
        )

        self.assertEqual(issues, [])

    def test_missing_required_stop(self):
        issues = check_required_stop(
            self.route,
            "garden",
        )

        self.assertEqual(len(issues), 1)
        self.assertIn("garden", issues[0])

    def test_no_required_stop(self):
        self.assertEqual(
            check_required_stop(self.route, None), []
        )

    def test_correct_reported_totals(self):
        self.assertEqual(check_route_totals(self.route), [])

    def test_incorrect_reported_time(self):
        self.route["total_minutes"] = 80
        issues = check_route_totals(self.route)

        self.assertEqual(len(issues), 1)
        self.assertIn("time", issues[0])

    def test_incorrect_reported_cost(self):
        self.route["total_cost_cents"] = 1200
        issues = check_route_totals(self.route)

        self.assertEqual(len(issues), 1)
        self.assertIn("cost", issues[0])

    def test_incorrect_time_and_cost(self):
        self.route["total_minutes"] = 100
        self.route["total_cost_cents"] = 2000

        issues = check_route_totals(self.route)

        self.assertEqual(len(issues), 2)

    def test_short_walking_segments(self):
        self.assertEqual(check_long_walks(self.route), [])

    def test_long_walking_segment(self):
        self.route["stops"][1]["walk_minutes"] = 15

        warnings = check_long_walks(self.route)

        self.assertEqual(len(warnings), 1)
        self.assertIn("15 minutes", warnings[0])
        self.assertIn("Three Lives & Company", warnings[0])

    def test_ten_minute_walk_is_acceptable(self):
        self.route["stops"][0]["walk_minutes"] = 10

        self.assertEqual(check_long_walks(self.route), [])

    def test_long_first_walk_starts_at_park(self):
        self.route["stops"][0]["walk_minutes"] = 12

        warnings = check_long_walks(self.route)

        self.assertIn("Washington Square Park", warnings[0])

    def test_enough_time_buffer(self):
        self.assertEqual(check_time_buffer(self.route, 90), [])

    def test_exact_five_minute_buffer(self):
        self.assertEqual(check_time_buffer(self.route, 60), [])

    def test_small_time_buffer(self):
        warnings = check_time_buffer(self.route, 57)

        self.assertEqual(len(warnings), 1)
        self.assertIn("2 minutes", warnings[0])

    def test_no_remaining_time(self):
        warnings = check_time_buffer(self.route, 55)

        self.assertEqual(len(warnings), 1)
        self.assertIn("0 minutes", warnings[0])

    def test_route_summary(self):
        summary = get_route_summary(
            self.route,
            time_limit=90,
            budget_cents=1500,
        )

        self.assertEqual(summary["stop_count"], 3)
        self.assertEqual(summary["walking_minutes"], 10)
        self.assertEqual(summary["visit_minutes"], 45)
        self.assertEqual(summary["total_minutes"], 55)
        self.assertEqual(summary["total_cost_cents"], 750)
        self.assertEqual(summary["remaining_minutes"], 35)
        self.assertEqual(summary["remaining_budget_cents"], 750)
        self.assertEqual(summary["longest_walk_minutes"], 5)
        self.assertEqual(summary["walking_percentage"], 18.2)

    def test_valid_demo_route(self):
        result = review_route(
            self.route,
            time_limit=90,
            budget_cents=1500,
            locked_place_id="bookstore",
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["warnings"], [])

    def test_demo_route_after_budget_reduction(self):
        result = review_route(
            self.route,
            time_limit=90,
            budget_cents=500,
            locked_place_id="bookstore",
        )

        self.assertFalse(result["valid"])
        self.assertEqual(len(result["issues"]), 1)
        self.assertIn("budget", result["issues"][0])

    def test_warning_does_not_invalidate_route(self):
        self.route["stops"][1]["walk_minutes"] = 12
        self.route["total_minutes"] = 62

        result = review_route(self.route, 90, 1500)

        self.assertTrue(result["valid"])
        self.assertEqual(len(result["warnings"]), 1)

    def test_negative_time_limit(self):
        with self.assertRaises(ValueError):
            review_route(self.route, -10, 1500)

    def test_negative_budget(self):
        with self.assertRaises(ValueError):
            review_route(self.route, 90, -100)

    def test_multiple_route_problems(self):
        result = review_route(
            self.route,
            time_limit=30,
            budget_cents=100,
            locked_place_id="missing",
        )

        self.assertFalse(result["valid"])
        self.assertEqual(len(result["issues"]), 3)

    def test_review_does_not_modify_route(self):
        original = deepcopy(self.route)

        review_route(self.route, 90, 1500)

        self.assertEqual(self.route, original)


if __name__ == "__main__":
    unittest.main()
