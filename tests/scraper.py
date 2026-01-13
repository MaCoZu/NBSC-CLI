import json
from datetime import datetime

import requests


def scrape_nbsc_data(dbcode, indicator_id, time_period=None):
    """
    Scrape data from NBSC API

    Args:
        dbcode: Database code (e.g., 'hgyd', 'csnd')
        id: Indicator code (e.g., 'A0B01')
        time_period: Time range - 'LAST12', 'LAST36', 'LAST60', or None for all

    Returns:
        List of (date, value) tuples
    """
    url = "https://data.stats.gov.cn/english/easyquery.htm"

    # Build filter conditions
    dfwds = [{"wdcode": "zb", "valuecode": id}]

    # Add time filter if specified
    if time_period:
        dfwds.append({"wdcode": "sj", "valuecode": time_period})

    params = {
        "m": "QueryData",
        "dbcode": dbcode,
        "rowcode": "zb",
        "colcode": "sj",
        "wds": "[]",
        "dfwds": json.dumps(dfwds, separators=(",", ":")),
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://data.stats.gov.cn/english/easyquery.htm?cn=A01",
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data: {e}")
        return None


def parse_nbsc_response(result, indicator_id):
    """Parse NBSC API response into clean data"""
    if not result or "returndata" not in result:
        return []

    datanodes = result.get("returndata", {}).get("datanodes", [])

    parsed_data = []
    for node in datanodes:
        code = node.get("code", "")
        if not code.startswith(f"zb.{indicator_id}"):
            continue

        # Parse date from code (e.g., "zb.A0B01.sj.202412")
        date_part = code.split(".")[-1]
        try:
            date = datetime.strptime(date_part[:6], "%Y%m").date()
            value = round(node["data"]["data"], 1)
            parsed.append((date, value))
        except (ValueError, KeyError):
            continue

    return sorted(parsed)  # Sort by date


def main():
    # Load catalog
    flat_index = load_catalog("all_indices.pkl")
    print(f"Loaded {len(flat_index)} indicators\n")

    print("=== NBSC Data Scraper ===")
    print("Search tips: 'manufacturing', 'name:pmi', 'id:A0B01'\n")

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

        # Select indicator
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
            print(f"\nDownloading {selected['id']}...")

            try:
                data = scrape_nbsc_data(
                    dbcode=selected["dbcode"],
                    indicator_code=selected["id"],
                    time_period=date_range,
                )

                # Save to CSV
                filename = f"{selected['id']}_{date_range or 'all'}.csv"
                save_to_csv(data, filename)
                print(f"✓ Saved to {filename}")

            except Exception as e:
                print(f"Error downloading: {e}")
