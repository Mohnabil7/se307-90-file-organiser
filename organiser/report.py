"""Writing results to a CSV file and printing tables on screen."""

import csv
from pathlib import Path

from organiser.scanner import format_size

CSV_COLUMNS = ["source", "destination", "status", "message"]


def write_csv_report(results, path):
    """Save the results of a run to a CSV file. Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in results:
            writer.writerow({key: row.get(key, "") for key in CSV_COLUMNS})
    return path


def print_summary(summary):
    """Print the output of scanner.summarise() as a small table."""
    if not summary:
        print("No files found.")
        return
    print(f"{'Category':<15}{'Files':>7}{'Size':>12}")
    print("-" * 34)
    total_count = 0
    total_size = 0
    for category in sorted(summary):
        info = summary[category]
        print(f"{category:<15}{info['count']:>7}{format_size(info['size']):>12}")
        total_count += info["count"]
        total_size += info["size"]
    print("-" * 34)
    print(f"{'Total':<15}{total_count:>7}{format_size(total_size):>12}")


def print_plan(plan, folder):
    """Show 'file -> new place' for every planned move, relative to the folder."""
    folder = Path(folder)
    for source, destination in plan:
        print(f"  {source.name}  ->  {destination.relative_to(folder)}")


def count_by_status(results):
    counts = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return counts
