"""Export Washington Square locations to a CSV file."""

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
    """Convert cents to a dollar amount with two decimal places."""
    return f"{cost_cents / 100:.2f}"


def safe_text(value):
    """Prevent spreadsheet programs from interpreting text as formulas."""
    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value

    return value


def filter_places(places, category=None, free_only=False):
    """Select places matching the requested filters."""
    selected = []

    for place in places:
        if category is not None:
            if place["category"].lower() != category.lower():
                continue

        if free_only and place["cost_cents"] != 0:
            continue

        selected.append(place)

    return selected


def build_csv_row(place):
    """Convert one place record into a spreadsheet row."""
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
    """Write the selected places without replacing an existing file."""
    output_path = Path(output_path)

    if output_path.suffix.lower() != ".csv":
        raise ValueError("The output file must have a .csv extension.")

    with output_path.open(
        "x",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=CSV_COLUMNS,
        )

        writer.writeheader()

        for place in places:
            writer.writerow(build_csv_row(place))

    return len(places)


def get_export_summary(places):
    """Calculate basic statistics for the exported locations."""
    free_count = sum(
        place["cost_cents"] == 0
        for place in places
    )

    total_cost = sum(
        place["cost_cents"]
        for place in places
    )

    categories = sorted({
        place["category"]
        for place in places
    })

    return {
        "total": len(places),
        "free": free_count,
        "paid": len(places) - free_count,
        "categories": categories,
        "total_cost_cents": total_cost,
    }


def print_export_summary(places, output_path):
    """Display information about the completed export."""
    summary = get_export_summary(places)

    print("\nWashington Square Place Export")
    print("-" * 35)

    print(f"Output file: {output_path}")
    print(f"Exported places: {summary['total']}")
    print(f"Free places: {summary['free']}")
    print(f"Paid places: {summary['paid']}")

    categories = ", ".join(summary["categories"])

    print(f"Categories: {categories}")
    print("Export completed successfully.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Export walking locations to CSV."
    )

    parser.add_argument(
        "output",
        type=Path,
        help="Destination CSV file.",
    )

    parser.add_argument(
        "--catalog",
        type=Path,
        default=DEFAULT_CATALOG,
        help="Source JSON catalog.",
    )

    parser.add_argument(
        "--category",
        help="Export only one category.",
    )

    parser.add_argument(
        "--free-only",
        action="store_true",
        help="Export only free locations.",
    )

    args = parser.parse_args(argv)

    try:
        places = load_catalog(args.catalog)

        selected = filter_places(
            places,
            category=args.category,
            free_only=args.free_only,
        )

        if not selected:
            print("No matching places found.", file=sys.stderr)
            return 1

        write_csv(selected, args.output)
        print_export_summary(selected, args.output)

    except FileExistsError:
        print(
            "The output file already exists. Choose another filename.",
            file=sys.stderr,
        )
        return 1

    except (OSError, ValueError) as error:
        print(f"Export failed: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
