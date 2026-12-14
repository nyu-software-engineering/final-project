"""Tests for exporting place data to CSV."""

import csv
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from web_app.export_places import (
    CSV_COLUMNS,
    build_csv_row,
    filter_places,
    format_cost,
    get_export_summary,
    main,
    print_export_summary,
    safe_text,
    write_csv,
)


class PlaceExportTests(unittest.TestCase):

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

        self.output = Path(self.directory.name) / "places.csv"
        self.catalog = Path(self.directory.name) / "places.json"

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
                "id": "cafe",
                "name": "Caffè Reggio",
                "category": "coffee",
                "coordinates": [40.73032, -74.00036],
                "cost_cents": 750,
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

        self.catalog.write_text(
            json.dumps(self.places),
            encoding="utf-8",
        )

    def read_output(self):
        with self.output.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:
            return list(csv.DictReader(file))

    def run_export(self, *options):
        output = io.StringIO()
        errors = io.StringIO()

        arguments = [
            str(self.output),
            "--catalog",
            str(self.catalog),
            *options,
        ]

        with redirect_stdout(output), redirect_stderr(errors):
            result = main(arguments)

        return result, output.getvalue(), errors.getvalue()

    def test_format_free_place(self):
        self.assertEqual(format_cost(0), "0.00")

    def test_format_whole_dollars(self):
        self.assertEqual(format_cost(500), "5.00")

    def test_format_dollars_and_cents(self):
        self.assertEqual(format_cost(750), "7.50")
        self.assertEqual(format_cost(1299), "12.99")

    def test_format_small_amount(self):
        self.assertEqual(format_cost(1), "0.01")

    def test_regular_text_is_unchanged(self):
        name = "Washington Square Arch"
        self.assertEqual(safe_text(name), name)

    def test_spreadsheet_formula_prefixes(self):
        examples = [
            "=1+1",
            "+123",
            "-123",
            "@example",
            "  =SUM(A1:A2)",
        ]

        for value in examples:
            with self.subTest(value=value):
                self.assertEqual(
                    safe_text(value),
                    "'" + value,
                )

    def test_filter_without_options(self):
        result = filter_places(self.places)
        self.assertEqual(result, self.places)

    def test_filter_by_category(self):
        result = filter_places(
            self.places,
            category="coffee",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "cafe")

    def test_category_filter_ignores_case(self):
        result = filter_places(
            self.places,
            category="BOOKS",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "bookstore")

    def test_free_places_only(self):
        result = filter_places(
            self.places,
            free_only=True,
        )

        self.assertEqual(len(result), 3)

        for place in result:
            self.assertEqual(place["cost_cents"], 0)

    def test_combined_filters(self):
        result = filter_places(
            self.places,
            category="park",
            free_only=True,
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], "arch")

    def test_no_matching_places(self):
        result = filter_places(
            self.places,
            category="coffee",
            free_only=True,
        )

        self.assertEqual(result, [])

    def test_unknown_category(self):
        result = filter_places(
            self.places,
            category="museum",
        )

        self.assertEqual(result, [])

    def test_empty_place_list(self):
        self.assertEqual(filter_places([]), [])

    def test_csv_row_has_expected_columns(self):
        row = build_csv_row(self.places[0])

        self.assertEqual(
            list(row.keys()),
            CSV_COLUMNS,
        )

    def test_coordinates_are_separated(self):
        row = build_csv_row(self.places[0])

        self.assertEqual(row["latitude"], 40.73124)
        self.assertEqual(row["longitude"], -73.99710)

    def test_csv_row_cost_conversion(self):
        row = build_csv_row(self.places[2])

        self.assertEqual(row["cost_usd"], "7.50")

    def test_write_csv_creates_file(self):
        count = write_csv(self.places, self.output)

        self.assertTrue(self.output.exists())
        self.assertEqual(count, 4)

    def test_exported_rows_match_original_order(self):
        write_csv(self.places, self.output)

        rows = self.read_output()

        expected = [
            place["id"] for place in self.places
        ]

        actual = [
            row["id"] for row in rows
        ]

        self.assertEqual(actual, expected)

    def test_export_preserves_accented_characters(self):
        write_csv(self.places, self.output)

        rows = self.read_output()

        self.assertEqual(rows[2]["name"], "Caffè Reggio")

    def test_export_handles_commas_in_names(self):
        self.places[0]["name"] = "Arch, Washington Square"

        write_csv(self.places, self.output)

        rows = self.read_output()

        self.assertEqual(
            rows[0]["name"],
            "Arch, Washington Square",
        )

    def test_export_handles_quotation_marks(self):
        self.places[0]["name"] = 'The "Arch"'

        write_csv(self.places, self.output)

        rows = self.read_output()

        self.assertEqual(rows[0]["name"], 'The "Arch"')

    def test_existing_file_is_not_overwritten(self):
        self.output.write_text(
            "Original content",
            encoding="utf-8",
        )

        with self.assertRaises(FileExistsError):
            write_csv(self.places, self.output)

        self.assertEqual(
            self.output.read_text(encoding="utf-8"),
            "Original content",
        )

    def test_invalid_file_extension(self):
        invalid = self.output.with_suffix(".txt")

        with self.assertRaises(ValueError):
            write_csv(self.places, invalid)

        self.assertFalse(invalid.exists())

    def test_empty_export_has_header(self):
        count = write_csv([], self.output)

        self.assertEqual(count, 0)
        self.assertEqual(self.read_output(), [])

        with self.output.open(encoding="utf-8-sig") as file:
            header = next(csv.reader(file))

        self.assertEqual(header, CSV_COLUMNS)

    def test_export_summary(self):
        summary = get_export_summary(self.places)

        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["free"], 3)
        self.assertEqual(summary["paid"], 1)
        self.assertEqual(summary["total_cost_cents"], 750)

    def test_empty_export_summary(self):
        summary = get_export_summary([])

        self.assertEqual(summary["total"], 0)
        self.assertEqual(summary["free"], 0)
        self.assertEqual(summary["paid"], 0)
        self.assertEqual(summary["categories"], [])

    def test_summary_categories_are_sorted(self):
        summary = get_export_summary(self.places)

        self.assertEqual(
            summary["categories"],
            ["books", "coffee", "outdoors", "park"],
        )

    def test_print_export_summary(self):
        output = io.StringIO()

        with redirect_stdout(output):
            print_export_summary(self.places, self.output)

        result = output.getvalue()

        self.assertIn("Exported places: 4", result)
        self.assertIn("Free places: 3", result)
        self.assertIn("Paid places: 1", result)
        self.assertIn("Export completed", result)

    def test_command_exports_all_places(self):
        result, output, errors = self.run_export()

        self.assertEqual(result, 0)
        self.assertEqual(errors, "")
        self.assertIn("Exported places: 4", output)
        self.assertEqual(len(self.read_output()), 4)

    def test_command_exports_free_places(self):
        result, output, _ = self.run_export("--free-only")

        self.assertEqual(result, 0)
        self.assertIn("Exported places: 3", output)

        for row in self.read_output():
            self.assertEqual(row["cost_usd"], "0.00")

    def test_command_exports_selected_category(self):
        result, _, _ = self.run_export(
            "--category",
            "coffee",
        )

        self.assertEqual(result, 0)

        rows = self.read_output()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "coffee")

    def test_command_rejects_no_matches(self):
        result, _, errors = self.run_export(
            "--category",
            "missing",
        )

        self.assertEqual(result, 1)
        self.assertIn("No matching places", errors)
        self.assertFalse(self.output.exists())

    def test_command_rejects_existing_file(self):
        self.output.write_text("Saved data", encoding="utf-8")

        result, _, errors = self.run_export()

        self.assertEqual(result, 1)
        self.assertIn("already exists", errors)

    def test_command_rejects_invalid_json(self):
        self.catalog.write_text("{broken", encoding="utf-8")

        result, _, errors = self.run_export()

        self.assertEqual(result, 1)
        self.assertIn("Export failed", errors)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
