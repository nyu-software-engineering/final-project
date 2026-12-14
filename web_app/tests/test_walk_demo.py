"""Tests for the Washington Square demonstration runner."""

import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.walk_demo import (
    DEFAULT_CATALOG,
    compare_routes,
    get_route_ids,
    get_visit_time,
    get_walking_time,
    load_catalog,
    main,
    money,
    print_catalog_overview,
    print_route_summary,
    print_stop_details,
    run_budget_demo,
    run_extra_scenarios,
    run_scenario,
)


class WalkDemoTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.places, cls.names = load_catalog(DEFAULT_CATALOG)

        with redirect_stdout(io.StringIO()):
            cls.original, cls.updated = run_budget_demo(
                cls.places,
                cls.names,
            )

    def capture_output(self, function, *args, **kwargs):
        output = io.StringIO()

        with redirect_stdout(output):
            function(*args, **kwargs)

        return output.getvalue()

    def test_load_default_catalog(self):
        self.assertGreaterEqual(len(self.places), 3)
        self.assertEqual(len(self.places), len(self.names))

    def test_catalog_contains_bookstore(self):
        self.assertIn("bookstore", self.names)

    def test_catalog_contains_free_places(self):
        self.assertTrue(
            any(place.cost_cents == 0 for place in self.places)
        )

    def test_format_money(self):
        self.assertEqual(money(0), "$0.00")
        self.assertEqual(money(500), "$5.00")
        self.assertEqual(money(750), "$7.50")
        self.assertEqual(money(1599), "$15.99")

    def test_load_catalog_from_standard_input(self):
        data = DEFAULT_CATALOG.read_text(encoding="utf-8")

        with patch("sys.stdin", io.StringIO(data)):
            places, names = load_catalog("-")

        self.assertEqual(places, self.places)
        self.assertEqual(names, self.names)

    def test_reject_empty_catalog(self):
        with patch("sys.stdin", io.StringIO("[]")):
            with self.assertRaises(ValueError):
                load_catalog("-")

    def test_reject_duplicate_place_ids(self):
        records = json.loads(
            DEFAULT_CATALOG.read_text(encoding="utf-8")
        )

        records[1]["id"] = records[0]["id"]

        with patch("sys.stdin", io.StringIO(json.dumps(records))):
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_catalog("-")

    def test_original_route_budget(self):
        self.assertLessEqual(
            self.original.total_cost_cents,
            1500,
        )

    def test_updated_route_budget(self):
        self.assertLessEqual(
            self.updated.total_cost_cents,
            500,
        )

    def test_bookstore_remains_after_replanning(self):
        self.assertIn(
            "bookstore",
            get_route_ids(self.original),
        )

        self.assertIn(
            "bookstore",
            get_route_ids(self.updated),
        )

    def test_budget_reduction_saves_money(self):
        self.assertLess(
            self.updated.total_cost_cents,
            self.original.total_cost_cents,
        )

    def test_route_time_calculation(self):
        for route in (self.original, self.updated):
            with self.subTest(route=route):
                walking = get_walking_time(route)
                visiting = get_visit_time(route)

                self.assertEqual(
                    walking + visiting,
                    route.total_minutes,
                )

                self.assertGreaterEqual(walking, 0)
                self.assertGreater(visiting, 0)

    def test_route_has_unique_stops(self):
        for route in (self.original, self.updated):
            ids = get_route_ids(route)

            self.assertEqual(len(ids), len(set(ids)))

    def test_catalog_overview_output(self):
        output = self.capture_output(
            print_catalog_overview,
            self.places,
        )

        self.assertIn("Available locations", output)
        self.assertIn("Free locations", output)
        self.assertIn("Paid locations", output)
        self.assertIn("Books", output)
        self.assertIn("Coffee", output)

    def test_stop_details_output(self):
        output = self.capture_output(
            print_stop_details,
            self.updated,
            self.names,
            "bookstore",
        )

        self.assertIn("Required stop", output)
        self.assertIn("Walking time", output)
        self.assertIn("Visit time", output)
        self.assertIn("Estimated cost", output)

    def test_every_stop_is_displayed(self):
        output = self.capture_output(
            print_stop_details,
            self.original,
            self.names,
        )

        for stop in self.original.stops:
            name = self.names[stop.place.id]
            self.assertIn(name, output)

    def test_stop_display_order(self):
        output = self.capture_output(
            print_stop_details,
            self.original,
            self.names,
        )

        positions = [
            output.index(self.names[stop.place.id])
            for stop in self.original.stops
        ]

        self.assertEqual(positions, sorted(positions))

    def test_route_summary_output(self):
        output = self.capture_output(
            print_route_summary,
            self.original,
            90,
            1500,
        )

        expected_cost = money(
            self.original.total_cost_cents
        )

        self.assertIn(expected_cost, output)
        self.assertIn("Time remaining", output)
        self.assertIn("Budget remaining", output)
        self.assertIn("Time spent walking", output)

    def test_route_comparison_output(self):
        output = self.capture_output(
            compare_routes,
            self.original,
            self.updated,
            self.names,
        )

        self.assertIn("Estimated savings", output)
        self.assertIn("Stops kept", output)
        self.assertIn("Stops removed", output)
        self.assertIn("Stops added", output)
        self.assertIn("bookstore is still included", output)

    def test_comparison_savings_amount(self):
        savings = (
            self.original.total_cost_cents
            - self.updated.total_cost_cents
        )

        output = self.capture_output(
            compare_routes,
            self.original,
            self.updated,
            self.names,
        )

        self.assertIn(
            f"Estimated savings: {money(savings)}",
            output,
        )

    def test_comparing_identical_routes(self):
        output = self.capture_output(
            compare_routes,
            self.original,
            self.original,
            self.names,
        )

        self.assertIn("Estimated savings: $0.00", output)
        self.assertIn("Time difference: +0 min", output)

    def test_impossible_scenario(self):
        output = io.StringIO()

        with redirect_stdout(output):
            route = run_scenario(
                "Impossible walk",
                self.places,
                self.names,
                minutes=1,
                budget=0,
                interests=("park",),
            )

        self.assertIsNone(route)
        self.assertIn("No route fits", output.getvalue())

    def test_extra_scenarios(self):
        output = self.capture_output(
            run_extra_scenarios,
            self.places,
            self.names,
        )

        self.assertIn("Free outdoor walk", output)
        self.assertIn("Short walk between classes", output)
        self.assertIn("Not enough time", output)

    def test_default_demo_command(self):
        output = io.StringIO()

        with patch("sys.argv", ["walk_demo"]):
            with redirect_stdout(output):
                result = main()

        self.assertEqual(result, 0)
        self.assertIn("Demo completed", output.getvalue())
        self.assertNotIn("Scenario 5", output.getvalue())

    def test_all_demo_command(self):
        output = io.StringIO()

        with patch("sys.argv", ["walk_demo", "--all"]):
            with redirect_stdout(output):
                result = main()

        self.assertEqual(result, 0)

        for number in range(1, 6):
            self.assertIn(
                f"Scenario {number}",
                output.getvalue(),
            )

    def test_missing_catalog_command(self):
        with TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.json"

            errors = io.StringIO()

            with patch(
                "sys.argv",
                ["walk_demo", "--catalog", str(missing)],
            ):
                with redirect_stderr(errors):
                    result = main()

        self.assertEqual(result, 1)
        self.assertIn("Demo error", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
