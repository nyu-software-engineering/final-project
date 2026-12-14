"""Test walking scenarios using the bundled Washington Square catalog."""

import json
import unittest
from pathlib import Path

from route_planner.planner import Place, plan_route


START = (40.7308, -73.9973)

CATALOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "web_app"
    / "sample_places.json"
)


def load_places():
    """Load the same catalog used by the web application."""
    records = json.loads(
        CATALOG_PATH.read_text(encoding="utf-8")
    )

    return [
        Place(
            id=record["id"],
            coordinates=tuple(record["coordinates"]),
            category=record["category"],
            cost_cents=record["cost_cents"],
            visit_minutes=record["visit_minutes"],
        )
        for record in records
    ]


class WalkScenarioTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.places = load_places()

    def generate_walk(
        self,
        minutes=90,
        budget=1500,
        interests=("books", "coffee"),
        locked=None,
    ):
        return plan_route(
            self.places,
            start=START,
            time_limit_minutes=minutes,
            budget_cents=budget,
            preferred_categories=interests,
            locked_place_id=locked,
        )

    def assert_valid_walk(self, route, minutes, budget):
        self.assertIsNotNone(route)

        self.assertIn(len(route.stops), (3, 4))

        ids = [stop.place.id for stop in route.stops]

        self.assertEqual(len(ids), len(set(ids)))

        self.assertLessEqual(route.total_minutes, minutes)
        self.assertLessEqual(route.total_cost_cents, budget)

        walking_time = sum(
            stop.walk_minutes for stop in route.stops
        )

        visit_time = sum(
            stop.place.visit_minutes for stop in route.stops
        )

        total_cost = sum(
            stop.place.cost_cents for stop in route.stops
        )

        self.assertEqual(
            route.total_minutes,
            walking_time + visit_time,
        )

        self.assertEqual(
            route.total_cost_cents,
            total_cost,
        )

    def test_standard_demo_walk(self):
        route = self.generate_walk()

        self.assert_valid_walk(route, 90, 1500)

        categories = {
            stop.place.category for stop in route.stops
        }

        self.assertIn("books", categories)
        self.assertIn("coffee", categories)

    def test_bookstore_is_available_for_demo(self):
        route = self.generate_walk()

        self.assertIsNotNone(route)

        ids = [stop.place.id for stop in route.stops]

        self.assertIn("bookstore", ids)

    def test_locked_bookstore(self):
        route = self.generate_walk(locked="bookstore")

        self.assert_valid_walk(route, 90, 1500)

        ids = [stop.place.id for stop in route.stops]

        self.assertIn("bookstore", ids)

    def test_reduced_budget_with_bookstore(self):
        route = self.generate_walk(
            budget=500,
            locked="bookstore",
        )

        self.assert_valid_walk(route, 90, 500)

        ids = [stop.place.id for stop in route.stops]

        self.assertIn("bookstore", ids)

    def test_budget_change_replaces_stops(self):
        original = self.generate_walk(budget=1500)

        updated = self.generate_walk(
            budget=500,
            locked="bookstore",
        )

        self.assert_valid_walk(original, 90, 1500)
        self.assert_valid_walk(updated, 90, 500)

        original_ids = {
            stop.place.id for stop in original.stops
        }

        updated_ids = {
            stop.place.id for stop in updated.stops
        }

        self.assertIn("bookstore", original_ids)
        self.assertIn("bookstore", updated_ids)

        self.assertGreater(original.total_cost_cents, 500)

        self.assertLess(
            updated.total_cost_cents,
            original.total_cost_cents,
        )

        self.assertNotEqual(original_ids, updated_ids)

    def test_free_outdoor_walk(self):
        route = self.generate_walk(
            minutes=60,
            budget=0,
            interests=("park", "outdoors"),
        )

        self.assert_valid_walk(route, 60, 0)

        for stop in route.stops:
            self.assertEqual(stop.place.cost_cents, 0)

    def test_short_park_walk(self):
        route = self.generate_walk(
            minutes=35,
            budget=0,
            interests=("park", "outdoors"),
        )

        self.assert_valid_walk(route, 35, 0)

    def test_one_minute_is_not_enough(self):
        route = self.generate_walk(minutes=1)

        self.assertIsNone(route)

    def test_zero_minute_walk(self):
        route = self.generate_walk(minutes=0)

        self.assertIsNone(route)

    def test_unaffordable_required_cafe(self):
        route = self.generate_walk(
            budget=0,
            locked="cafe",
        )

        self.assertIsNone(route)

    def test_unknown_required_stop(self):
        with self.assertRaises(ValueError):
            self.generate_walk(locked="unknown-place")

    def test_negative_budget(self):
        with self.assertRaises(ValueError):
            self.generate_walk(budget=-1)

    def test_negative_time_limit(self):
        with self.assertRaises(ValueError):
            self.generate_walk(minutes=-1)

    def test_no_interest_selected(self):
        route = self.generate_walk(interests=())

        self.assert_valid_walk(route, 90, 1500)

    def test_unknown_interest(self):
        route = self.generate_walk(
            interests=("unknown",),
        )

        self.assert_valid_walk(route, 90, 1500)

    def test_duplicate_interests(self):
        original = self.generate_walk(
            interests=("books", "coffee"),
        )

        repeated = self.generate_walk(
            interests=("books", "books", "coffee"),
        )

        self.assertEqual(original, repeated)

    def test_same_inputs_generate_same_route(self):
        first = self.generate_walk()
        second = self.generate_walk()

        self.assertIsNotNone(first)
        self.assertEqual(first, second)

    def test_catalog_order_does_not_change_route(self):
        original = self.generate_walk()

        reversed_route = plan_route(
            list(reversed(self.places)),
            start=START,
            time_limit_minutes=90,
            budget_cents=1500,
            preferred_categories=("books", "coffee"),
        )

        self.assertEqual(original, reversed_route)

    def test_generated_stops_exist_in_catalog(self):
        route = self.generate_walk()

        self.assertIsNotNone(route)

        available = {
            place.id for place in self.places
        }

        for stop in route.stops:
            self.assertIn(stop.place.id, available)

    def test_walking_times_are_nonnegative(self):
        route = self.generate_walk()

        self.assertIsNotNone(route)

        for stop in route.stops:
            self.assertGreaterEqual(stop.walk_minutes, 0)

    def test_locked_stop_appears_once(self):
        route = self.generate_walk(locked="arch")

        self.assertIsNotNone(route)

        ids = [stop.place.id for stop in route.stops]

        self.assertEqual(ids.count("arch"), 1)

    def test_multiple_time_and_budget_combinations(self):
        scenarios = [
            (30, 0),
            (45, 500),
            (60, 1000),
            (90, 1500),
            (120, 2000),
        ]

        for minutes, budget in scenarios:
            with self.subTest(minutes=minutes, budget=budget):
                route = self.generate_walk(
                    minutes=minutes,
                    budget=budget,
                )

                if minutes >= 45:
                    self.assertIsNotNone(route)

                if route is not None:
                    self.assert_valid_walk(
                        route,
                        minutes,
                        budget,
                    )


if __name__ == "__main__":
    unittest.main()
