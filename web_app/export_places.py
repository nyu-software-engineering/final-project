"""Export Washington Square places to an Excel-compatible CSV file."""

import argparse
import csv
import sys
from pathlib import Path

from web_app.check_places import DEFAULT_CATALOG, load_catalog

CSV_COLUMNS = [
    "id",
    "name",
    "category",
    "latitude",
    "longitude",
    "cost_usd",
    "visit_minutes",
]


def format_cost(cost_cents):
    """Return USD with exactly two decimal places."""
    return f"{cost_cents / 100:.2f}"


def safe_text(value):
    """Keep spreadsheet formula prefixes as text."""
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def filter_places(places, category=None, free_only=False):
    """Keep catalog order when applying either or both filters."""
    return [
        place
        for place in places
        if (category is None or place["category"].casefold() == category.casefold())
        and (not free_only or place["cost_cents"] == 0)
    ]


def build_csv_row(place):
    """Split map coordinates and convert cents to dollars."""
    latitude, longitude = place["coordinates"]
    return {
        "id": safe_text(place["id"]),
        "name": safe_text(place["name"]),
        "category": safe_text(place["category"]),
        "latitude": latitude,
        "longitude": longitude,
        "cost_usd": format_cost(place["cost_cents"]),
        "visit_minutes": place["visit_minutes"],
    }


def write_csv(places, output_path):
    """Create a new CSV and refuse to overwrite an existing file."""
    path = Path(output_path)
    if path.suffix.lower() != ".csv":
        raise ValueError("The output file must have a .csv extension.")

    with path.open("x", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(build_csv_row(place) for place in places)
    return len(places)


def get_export_summary(places):
    """Summarize only the selected rows."""
    free = sum(place["cost_cents"] == 0 for place in places)
    return {
        "total": len(places),
        "free": free,
        "paid": len(places) - free,
        "categories": sorted({place["category"] for place in places}),
        "total_cost_cents": sum(place["cost_cents"] for place in places),
    }


def print_export_summary(places, output_path):
    stats = get_export_summary(places)
    print("\nWashington Square Place Export")
    print("-" * 35)
    print(f"Output file: {output_path}")
    print(f"Exported places: {stats['total']}")
    print(f"Free places: {stats['free']}")
    print(f"Paid places: {stats['paid']}")
    print(f"Categories: {', '.join(stats['categories'])}")
    print("Export completed successfully.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination CSV file.")
    parser.add_argument(
        "--catalog", type=Path, default=DEFAULT_CATALOG, help="Source JSON catalog."
    )
    parser.add_argument("--category", help="Export only one category.")
    parser.add_argument(
        "--free-only", action="store_true", help="Export only free locations."
    )
    args = parser.parse_args(argv)

    try:
        places = filter_places(
            load_catalog(args.catalog), args.category, args.free_only
        )
        if not places:
            print("No matching places found.", file=sys.stderr)
            return 1
        write_csv(places, args.output)
    except FileExistsError:
        print(
            "The output file already exists. Choose another filename.", file=sys.stderr
        )
        return 1
    except (OSError, ValueError) as error:
        print(f"Export failed: {error}", file=sys.stderr)
        return 1

    print_export_summary(places, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
