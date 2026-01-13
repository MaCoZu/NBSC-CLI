import pickle
from pathlib import Path


def flatten_catalog(catalog):
    """Flatten catalog once"""
    flat_index = []
    for dbcode, indicators in catalog.items():
        for id, info in indicators.items():
            flat_index.append(
                {
                    "dbcode": dbcode,
                    "id": id,
                    "name": info.get("name", ""),
                    "is_parent": info.get("is_parent", False),
                }
            )
    return flat_index


def load_catalog(pickle_file):
    """Load catalog with caching of flattened index"""
    catalog_path = Path(pickle_file)
    cache_path = catalog_path.with_suffix(".flat.pkl")

    # Check if flat cache exists and is newer than source
    if cache_path.exists() and cache_path.stat().st_mtime > catalog_path.stat().st_mtime:
        print("Loading cached index...")
        with open(cache_path, "rb") as f:
            return pickle.load(f)

    # Flatten and cache
    print("Building search index...")
    with open(catalog_path, "rb") as f:
        catalog = pickle.load(f)

    flat_index = flatten_catalog(catalog)

    with open(cache_path, "wb") as f:
        pickle.dump(flat_index, f)

    return flat_index


def search_indicators(flat_index, query, field=None):
    """Search by specific field or all fields"""
    query = query.lower()

    if field == "name":
        return [r for r in flat_index if query in r["name"].lower()]
    elif field == "id":
        return [r for r in flat_index if query in r["id"].lower()]
    elif field == "dbcode":
        return [r for r in flat_index if query in r["dbcode"].lower()]
    else:
        # Search all fields
        return [
            r
            for r in flat_index
            if query in r["name"].lower()
            or query in r["id"].lower()
            or query in r["dbcode"].lower()
        ]


def display_table(results, limit=20):
    """Display results in formatted table"""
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
    print(f"{'#':<4} {'Name':<{max_name}} {'Code':<{max_id}} {'Database':<{max_db}}")
    print(f"{'-' * 4} {'-' * max_name} {'-' * max_id} {'-' * max_db}")

    # Rows
    for i, r in enumerate(shown, 1):
        name = r["name"][:47] + "..." if len(r["name"]) > 50 else r["name"]
        parent = "*" if r["is_parent"] else " "
        print(f"{i:<3}{parent} {name:<{max_name}} {r['id']:<{max_id}} {r['dbcode']:<{max_db}}")

    print("\n* = Parent category")
    return shown


def parse_query(query_string):
    """Parse search query for field-specific searches"""
    # Supports: "name:manufacturing", "id:A0B01", or plain "manufacturing"
    if ":" in query_string:
        field, query = query_string.split(":", 1)
        field = field.strip().lower()
        query = query.strip()
        if field in ["name", "id", "dbcode"]:
            return field, query

    return None, query_string.strip()


def select_indicator(results):
    """Select from results"""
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


def get_date_range():
    """Date range selection"""
    options = {"1": "LAST12", "2": "LAST36", "3": "LAST60", "4": None}

    print("\n1. Last 12m  2. Last 36m  3. Last 60m  4. All")
    choice = input("Date range [2]: ").strip() or "2"
    return options.get(choice, "LAST36")


def main():
    # Load with caching
    flat_index = load_catalog("all_indices.pkl")
    print(f"Loaded {len(flat_index)} indicators\n")

    print("=== NBSC Indicator Browser ===")
    print("Search tips:")
    print("  - Plain search: 'manufacturing' (searches all fields)")
    print("  - Field search: 'name:pmi' or 'id:A0B' or 'dbcode:hgyd'\n")

    while True:
        query_input = input("Search (or 'q' to quit): ").strip()

        if query_input.lower() == "q":
            break

        if not query_input:
            continue

        # Parse and search
        field, query = parse_query(query_input)
        results = search_indicators(flat_index, query, field)
        shown = display_table(results)

        if not shown:
            continue

        # Select
        selected = select_indicator(shown)
        if not selected:
            continue

        # Date range
        date_range = get_date_range()

        # Confirm
        print(f"\n✓ {selected['name']}")
        print(f"  Code: {selected['id']}")
        print(f"  Database: {selected['dbcode']}")
        print(f"  Range: {date_range or 'All available'}")

        if input("\nDownload? (y/n): ").lower() == "y":
            print(f"\n[Downloading {selected['id']}...]")
            # Your scraper:
            # data = scrape_data(selected['dbcode'], selected['id'], date_range)
            # save_data(data, f"{selected['id']}.csv")


if __name__ == "__main__":
    main()
