"""
CLI interface for NBSC Scraper

This module provides command-line commands for searching and downloading
indicators from the National Bureau of Statistics of China.
"""

import argparse
import csv
import sys
from typing import Any, Dict, List, Optional

from ..core.api import NBSCAPIClient
from ..core.catalog import CatalogManager, CatalogNotFoundError
from ..utils.constants import DB_METADATA, FREQUENCY_LABELS


def display_table(results: List[Dict[str, Any]], limit: int = 20) -> List[Dict[str, Any]]:
    """Display search results in a formatted table."""
    if not results:
        print("No results found.")
        return []

    shown = results[:limit]

    # Calculate column widths
    max_name = min(max(len(r["name"]) for r in shown), 50)
    max_id = max(len(r["id"]) for r in shown)
    max_db = max(len(r["dbcode"]) for r in shown)

    # Header
    print(f"\nFound {len(results)} results (showing {len(shown)}):\n")
    print(f"{'#':<4} {'Name':<{max_name}} {'Code':<{max_id}} {'DB':<{max_db}} {'Freq':<4}")
    print(f"{'-' * 4} {'-' * max_name} {'-' * max_id} {'-' * max_db} {'-' * 4}")

    # Rows
    for i, r in enumerate(shown, 1):
        name = r["name"][:47] + "..." if len(r["name"]) > 50 else r["name"]
        parent = "*" if r.get("is_parent", False) else " "
        freq = r.get("frequency", "?")
        print(
            f"{i:<3}{parent} {name:<{max_name}} {r['id']:<{max_id}} {r['dbcode']:<{max_db}} {freq:<4}"
        )

    print("\n* = Parent category")
    return shown


def select_indicator(results: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Interactive selection from search results."""
    while True:
        choice = input("\nSelect # (Enter to search again): ").strip()
        if not choice:
            return None

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(results):
                return results[idx]
        except ValueError:
            pass
        print("Invalid selection.")


def save_to_csv(data: Dict[str, Any], filename: str) -> None:
    """Save timeseries data to CSV file."""
    if not data or "returndata" not in data:
        print("No data to save.")
        return

    datanodes = data.get("returndata", {}).get("datanodes", [])
    if not datanodes:
        print("No data points found.")
        return

    # Parse data
    rows = []
    for node in datanodes:
        code = node.get("code", "")
        date_part = code.split(".")[-1] if "." in code else ""
        value = node.get("data", {}).get("data")

        if date_part and value is not None:
            rows.append({"date": date_part, "value": value})

    if not rows:
        print("No valid data points to save.")
        return

    # Sort by date
    rows.sort(key=lambda x: x["date"])

    # Write to CSV
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "value"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"✓ Saved {len(rows)} data points to {filename}")


def cmd_search(args):
    """Search command: Search for indicators."""
    catalog_path = args.catalog or "all_indices.pkl"

    try:
        manager = CatalogManager(catalog_path=catalog_path)
        manager.load()
    except CatalogNotFoundError:
        print(f"Error: Catalog not found at {catalog_path}")
        print("Please build the catalog first using: nbsc-build")
        return 1

    # Parse query
    field = None
    query = args.query
    if ":" in query:
        parts = query.split(":", 1)
        if parts[0].lower() in ["name", "id", "dbcode"]:
            field = parts[0].lower()
            query = parts[1].strip()

    # Search
    results = manager.search(query, field=field, limit=args.limit)

    if not results:
        print("No results found.")
        return 0

    # Display
    display_table(results, limit=min(args.limit or 20, 100))
    return 0


def cmd_interactive(args):
    """Interactive mode: Search and download indicators interactively."""
    catalog_path = args.catalog or "all_indices.pkl"

    try:
        manager = CatalogManager(catalog_path=catalog_path)
        manager.load()
        print(f"✓ Loaded {len(manager.flat_index)} indicators\n")
    except CatalogNotFoundError:
        print(f"Error: Catalog not found at {catalog_path}")
        print("Please build the catalog first using: nbsc-build")
        return 1

    print("=== NBSC Indicator Browser ===")
    print("Search tips:")
    print("  - Plain search: 'manufacturing' (searches all fields)")
    print("  - Field search: 'name:pmi' or 'id:A0B' or 'dbcode:hgyd'\n")

    api_client = NBSCAPIClient()

    while True:
        query_input = input("Search (or 'q' to quit): ").strip()

        if query_input.lower() == "q":
            break

        if not query_input:
            continue

        # Parse query
        field = None
        query = query_input
        if ":" in query:
            parts = query.split(":", 1)
            if parts[0].lower() in ["name", "id", "dbcode"]:
                field = parts[0].lower()
                query = parts[1].strip()

        # Search
        results = manager.search(query, field=field)
        shown = display_table(results)

        if not shown:
            continue

        # Select indicator
        selected = select_indicator(shown)
        if not selected:
            continue

        # Get frequency
        frequency = selected.get("frequency", "Unknown")
        freq_label = FREQUENCY_LABELS.get(frequency, frequency)

        # Date range
        print("\n1. Last 12 periods  2. Last 36 periods  3. Last 60 periods  4. All")
        date_choice = input("Date range [2]: ").strip() or "2"
        date_range = {"1": "LAST12", "2": "LAST36", "3": "LAST60", "4": None}.get(
            date_choice, "LAST36"
        )

        # Confirm
        print(f"\n✓ {selected['name']}")
        print(f"  Code: {selected['id']}")
        print(f"  Database: {selected['dbcode']}")
        print(f"  Frequency: {freq_label} ({frequency})")
        print(f"  Range: {date_range or 'All available'}")

        if input("\nDownload? (y/n): ").lower() == "y":
            print(f"\nDownloading {selected['id']}...")

            try:
                data = api_client.query_data(
                    dbcode=selected["dbcode"],
                    indicator_id=selected["id"],
                    time_period=date_range,
                )

                # Save to CSV
                freq_suffix = frequency.lower() if frequency else "unk"
                range_suffix = date_range.lower() if date_range else "all"
                filename = f"{selected['id']}_{freq_suffix}_{range_suffix}.csv"
                save_to_csv(data, filename)

            except Exception as e:
                print(f"✗ Error downloading: {e}")

    api_client.close()
    return 0


def cmd_info(args):
    """Info command: Show catalog statistics."""
    catalog_path = args.catalog or "all_indices.pkl"

    try:
        manager = CatalogManager(catalog_path=catalog_path)
        manager.load()
    except CatalogNotFoundError:
        print(f"Error: Catalog not found at {catalog_path}")
        print("Please build the catalog first using: nbsc-build")
        return 1

    stats = manager.get_statistics()

    print("\n=== Catalog Statistics ===\n")
    print(f"Total indicators: {stats['total_indicators']}")
    print(f"Databases: {len(stats['databases'])}")
    print(f"Parent nodes: {stats['parent_nodes']}")
    print(f"Leaf nodes: {stats['leaf_nodes']}")

    print("\nBy database:")
    for dbcode, count in stats["database_counts"].items():
        meta = DB_METADATA.get(dbcode, {})
        desc = meta.get("description", "Unknown")
        freq = meta.get("frequency", "?")
        print(f"  {dbcode:6} ({freq}) | {count:5} indicators | {desc}")

    print("\nBy frequency:")
    for freq, count in stats["frequency_counts"].items():
        label = FREQUENCY_LABELS.get(freq, freq)
        print(f"  {freq} ({label:10}) | {count:5} indicators")

    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="NBSC Scraper - Download Chinese National Bureau of Statistics data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--catalog",
        help="Path to catalog file (default: all_indices.pkl)",
        default="all_indices.pkl",
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search for indicators")
    search_parser.add_argument("query", help="Search query (supports field:query syntax)")
    search_parser.add_argument(
        "-l", "--limit", type=int, default=20, help="Maximum results to show (default: 20)"
    )

    # Interactive command
    interactive_parser = subparsers.add_parser("interactive", help="Interactive mode (default)")

    # Info command
    info_parser = subparsers.add_parser("info", help="Show catalog statistics")

    args = parser.parse_args()

    # Default to interactive if no command specified
    if not args.command:
        args.command = "interactive"

    # Route to appropriate command
    commands = {
        "search": cmd_search,
        "interactive": cmd_interactive,
        "info": cmd_info,
    }

    cmd_func = commands.get(args.command)
    if cmd_func:
        return cmd_func(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
