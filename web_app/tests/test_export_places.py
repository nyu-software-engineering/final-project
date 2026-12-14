"""Check CSV files and console output with a small, independent catalog."""

import csv
import io
import json
import unittest
from codecs import BOM_UTF8
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from web_app.export_places import (
    build_csv_row,
    filter_places,
    get_export_summary,
    main,
    write_csv,
)

HEADER = [
    "id",
    "name",
    "category",
    "latitude",
    "longitude",
    "cost_usd",
    "visit_minutes",
]


class PlaceExportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "places.csv"
        self.catalog = self.output.with_suffix(".json")
        self.places = [
            dict(
                id="arch",
                name='Arch, "North"',
                category="park",
                coordinates=[40.73124, -73.9971],
                cost_cents=0,
                visit_minutes=8,
            ),
            dict(
                id="cafe",
                name="Caffè Reggio",
                category="coffee",
                coordinates=[40.73032, -74.00036],
                cost_cents=750,
                visit_minutes=15,
            ),
            dict(
                id="books",
                name="Bookstore",
                category="books",
                coordinates=[40.73436, -74.00153],
                cost_cents=0,
                visit_minutes=20,
            ),
            dict(
                id="garden",
                name="Garden",
                category="outdoors",
                coordinates=[40.73443, -73.9995],
                cost_cents=0,
                visit_minutes=5,
            ),
        ]
        self.catalog.write_text(json.dumps(self.places), encoding="utf-8")

    def run_export(self, *options):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = main([str(self.output), "--catalog", str(self.catalog), *options])
        return code, output.getvalue(), errors.getvalue()

    def read_rows(self):
        with self.output.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            self.assertEqual(reader.fieldnames, HEADER)
            return list(reader)

    def test_export_preserves_order_text_and_units(self):
        code, summary, errors = self.run_export()
        self.assertEqual((code, errors), (0, ""))
        self.assertTrue(self.output.read_bytes().startswith(BOM_UTF8))
        rows = self.read_rows()
        self.assertEqual(
            [row["id"] for row in rows], ["arch", "cafe", "books", "garden"]
        )
        for row, place in zip(rows, self.places):
            self.assertEqual(row["name"], place["name"])
            self.assertEqual(row["category"], place["category"])
            self.assertEqual(
                [float(row["latitude"]), float(row["longitude"])], place["coordinates"]
            )
            self.assertEqual(int(row["visit_minutes"]), place["visit_minutes"])
        for line in (
            "Exported places: 4",
            "Free places: 3",
            "Paid places: 1",
            "Categories: books, coffee, outdoors, park",
            "Export completed",
        ):
            self.assertIn(line, summary)

    def test_summary_keeps_costs_in_cents(self):
        self.assertEqual(get_export_summary(self.places)["total_cost_cents"], 750)
        self.assertEqual(
            get_export_summary([]),
            {
                "total": 0,
                "free": 0,
                "paid": 0,
                "categories": [],
                "total_cost_cents": 0,
            },
        )

    def test_costs_use_two_decimal_places(self):
        for cents, expected in [
            (0, "0.00"),
            (1, "0.01"),
            (500, "5.00"),
            (750, "7.50"),
            (1299, "12.99"),
        ]:
            with self.subTest(cents=cents):
                row = build_csv_row({**self.places[0], "cost_cents": cents})
                self.assertEqual(row["cost_usd"], expected)

    def test_formula_prefixes_in_all_text_columns(self):
        for field in ("id", "name", "category"):
            for value in ("=1+1", "+123", "-123", "@example", "  =SUM(A1:A2)"):
                with self.subTest(field=field, value=value):
                    row = build_csv_row({**self.places[0], field: value})
                    self.assertEqual(row[field], "'" + value)

    def test_filters_and_summary_agree(self):
        cases = [
            (["--free-only"], ["arch", "books", "garden"], 3),
            (["--category", "COFFEE"], ["cafe"], 0),
            (["--category", "park", "--free-only"], ["arch"], 1),
        ]
        for index, (options, expected, free) in enumerate(cases):
            with self.subTest(options=options):
                self.output = self.output.with_name(f"filtered-{index}.csv")
                code, summary, errors = self.run_export(*options)
                self.assertEqual((code, errors), (0, ""))
                self.assertEqual([row["id"] for row in self.read_rows()], expected)
                self.assertIn(f"Exported places: {len(expected)}", summary)
                self.assertIn(f"Free places: {free}", summary)
                self.assertIn(f"Paid places: {len(expected) - free}", summary)

    def test_no_matches_do_not_create_a_file(self):
        for options in (
            ["--category", "museum"],
            ["--category", "coffee", "--free-only"],
        ):
            with self.subTest(options=options):
                code, _, errors = self.run_export(*options)
                self.assertEqual(code, 1)
                self.assertIn("No matching places", errors)
                self.assertFalse(self.output.exists())

    def test_empty_rows_still_write_a_header(self):
        self.assertEqual(filter_places([]), [])
        self.assertEqual(write_csv([], self.output), 0)
        self.assertEqual(self.read_rows(), [])

    def test_existing_file_is_unchanged(self):
        self.output.write_bytes(b"original")
        code, _, errors = self.run_export()
        self.assertEqual(code, 1)
        self.assertIn("already exists", errors)
        self.assertEqual(self.output.read_bytes(), b"original")

    def test_bad_extension(self):
        self.output = self.output.with_suffix(".txt")
        code, _, errors = self.run_export()
        self.assertEqual(code, 1)
        self.assertIn(".csv", errors)
        self.assertFalse(self.output.exists())

    def test_invalid_catalog(self):
        self.catalog.write_text("{broken", encoding="utf-8")
        code, _, errors = self.run_export()
        self.assertEqual(code, 1)
        self.assertIn("Export failed", errors)
        self.assertFalse(self.output.exists())
