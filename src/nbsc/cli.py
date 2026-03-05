"""Command-line interface for NBSC scraper."""

import csv
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer

from .api import NBSCClient, NBSCError
from .catalog import Catalog

app = typer.Typer(help="Download data from China's National Bureau of Statistics")


def _convert_date_to_standard(date_str: str, frequency: str) -> str:
    """Convert NBSC date format to YYYY-MM-DD standard format.

    Args:
        date_str: Raw date from API (e.g., "202512", "2025D", "2025")
        frequency: Frequency code ("M", "Q", or "A")

    Returns:
        Standardized date string in YYYY-MM-DD format
    """
    try:
        if frequency == "M":
            # Monthly: "202512" -> "2025-12-01"
            if len(date_str) >= 6:
                year = date_str[:4]
                month = date_str[4:6]
                return f"{year}-{month}-01"
        elif frequency == "Q":
            # Quarterly: "2025D" -> "2025-10-01" (A=Q1=01, B=Q2=04, C=Q3=07, D=Q4=10)
            if len(date_str) >= 5:
                year = date_str[:4]
                quarter = date_str[4]
                quarter_months = {"A": "01", "B": "04", "C": "07", "D": "10"}
                month = quarter_months.get(quarter, "01")
                return f"{year}-{month}-01"
        elif frequency == "A":
            # Annual: "2025" -> "2025-01-01"
            return f"{date_str}-01-01"
    except (IndexError, ValueError):
        pass

    # Fallback: return as-is if parsing fails
    return date_str


@app.command()
def build():
    """Build indicator catalog from NBSC API."""
    catalog = Catalog()
    catalog.build()


@app.command()
def tree(code: Optional[str] = typer.Argument(None, help="Parent node code (omit for root)")):
    """Browse indicator hierarchy."""
    catalog = Catalog()
    if not catalog.load():
        typer.echo("Error: Catalog not found. Run 'nbsc build' first.")
        raise typer.Exit(1)

    # Get nodes to display
    if code:
        # Show children of specific node
        parent = catalog.get(code)
        if not parent:
            typer.echo(f"Error: Node '{code}' not found.")
            raise typer.Exit(1)

        if not parent.get("is_parent", False):
            typer.echo(f"Error: '{code}' is a dataset, not a category.")
            typer.echo(f"Use: nbsc download {code}")
            raise typer.Exit(1)

        nodes = catalog.get_children(code)
        typer.echo(f"Children of: {parent['name']} ({code})\n")
    else:
        # Show root level nodes
        nodes = catalog.get_root_nodes()
        typer.echo("Root Categories:\n")

    if not nodes:
        typer.echo("No child nodes found.")
        return

    # Sort by code
    nodes = sorted(nodes, key=lambda x: x["code"])

    # Display nodes
    typer.echo(f"{'Type':<6} {'Code':<10} {'Name':<60} {'Info'}")
    typer.echo("-" * 100)

    for node in nodes:
        is_parent = node.get("is_parent", False)
        type_marker = "[DIR]" if is_parent else "[DATA]"
        code_str = node["code"][:10]
        name = node["name"][:60]

        if is_parent:
            # Count children
            children = catalog.get_children(node["code"])
            info = f"({len(children)} children)"
        else:
            # Show frequency and database
            freq = node.get("frequency_label", "")
            db = node["dbcode"]
            info = f"{freq}, {db}"

        typer.echo(f"{type_marker:<6} {code_str:<10} {name:<60} {info}")


@app.command()
def search(
    query: str = typer.Argument(..., help="Search term"),
    limit: int = typer.Option(50, "--limit", "-l", help="Max results"),
    all: bool = typer.Option(False, "--all", help="Show both parents and leaves"),
    parents: bool = typer.Option(False, "--parents", help="Show only parent nodes"),
):
    """Search indicators in the catalog."""
    catalog = Catalog()
    if not catalog.load():
        typer.echo("Error: Catalog not found. Run 'nbsc build' first.")
        raise typer.Exit(1)

    results = catalog.search(query, limit=limit)

    if not results:
        typer.echo(f"No results found for '{query}'")
        return

    # Apply filters
    if not all:
        if parents:
            results = [r for r in results if r.get("is_parent", False)]
        else:
            # Default: leaves only
            results = [r for r in results if not r.get("is_parent", False)]

    if not results:
        filter_msg = "parent nodes" if parents else "datasets"
        typer.echo(f"No {filter_msg} found for '{query}'")
        return

    typer.echo(f"Found {len(results)} results:\n")
    typer.echo(f"{'Type':<6} {'Code':<10} {'Name':<55} {'DB':<6} {'Freq':<10}")
    typer.echo("-" * 90)

    for result in results:
        type_marker = "[DIR]" if result.get("is_parent", False) else "[DATA]"
        code_str = result["code"][:10]
        name = result["name"][:55]
        db = result["dbcode"]
        freq = result.get("frequency_label", "")[:10]
        typer.echo(f"{type_marker:<6} {code_str:<10} {name:<55} {db:<6} {freq:<10}")


@app.command()
def download(
    code: str = typer.Argument(..., help="Indicator code (e.g., A0101)"),
    last: Optional[int] = typer.Option(
        None,
        "--last",
        help="Number of recent periods (e.g., 13, 24, 36, or any number)",
    ),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output CSV file"),
):
    """Download indicator data to CSV."""
    catalog = Catalog()
    if not catalog.load():
        typer.echo("Error: Catalog not found. Run 'nbsc build' first.")
        raise typer.Exit(1)

    # Get indicator info
    indicator = catalog.get(code)
    if not indicator:
        typer.echo(f"Error: Indicator '{code}' not found.")
        raise typer.Exit(1)

    # Validate it's a leaf node (dataset), not a parent
    if indicator.get("is_parent", False):
        typer.echo(f"Error: '{code}' is a category, not a dataset.")
        typer.echo("\nUse one of these commands to find datasets:")
        typer.echo(f"  nbsc tree {code}    # Browse children")
        typer.echo(f"  nbsc search {code}  # Search within category")
        raise typer.Exit(1)

    typer.echo(f"\nDownloading: {indicator['name']}")
    typer.echo(f"Code: {code}")
    typer.echo(f"Database: {indicator['dbcode']}")
    typer.echo(f"Frequency: {indicator.get('frequency_label', 'Unknown')}")
    if last:
        typer.echo(f"Periods: Last {last}")
    else:
        typer.echo("Periods: All available")
    typer.echo()

    # Query data
    try:
        with NBSCClient() as client:
            data = client.query_data(
                indicator["dbcode"],
                code,
                last_n=last,
            )
    except NBSCError as e:
        typer.echo(f"Error: {e}")
        raise typer.Exit(1)

    # Extract data points
    datanodes = data.get("returndata", {}).get("datanodes", [])
    if not datanodes:
        typer.echo("No data available for this indicator.")
        return

    # Extract indicator names from wdnodes metadata
    indicator_names = {}  # {indicator_code: "Full English Name (unit)"}
    wdnodes = data.get("returndata", {}).get("wdnodes", [])

    for wdnode_group in wdnodes:
        if wdnode_group.get("wdcode") == "zb":  # Indicator dimension
            nodes = wdnode_group.get("nodes", [])
            for node in nodes:
                ind_code = node.get("code", "")
                name = node.get("name", "")
                unit = node.get("unit", "")
                # Combine name with unit in parentheses if unit exists
                full_name = f"{name} ({unit})" if unit else name
                indicator_names[ind_code] = full_name

    # Build data structures for all sub-indicators
    indicator_data = {}  # {indicator_code: {raw_date: value, ...}}
    all_raw_dates = set()

    # Parse all data nodes
    for node in datanodes:
        wds = node.get("wds", [])
        value_data = node.get("data", {})

        # Extract indicator code and date from wds
        indicator_code = None
        raw_date = None

        for wd in wds:
            if wd.get("wdcode") == "zb":
                indicator_code = wd.get("valuecode", "")
            elif wd.get("wdcode") == "sj":
                raw_date = wd.get("valuecode", "")

        if not indicator_code or not raw_date:
            continue

        # Extract value
        value = value_data.get("data", value_data.get("strdata", ""))
        if not value:
            continue

        # Store data point with raw date
        if indicator_code not in indicator_data:
            indicator_data[indicator_code] = {}
        indicator_data[indicator_code][raw_date] = value
        all_raw_dates.add(raw_date)

    if not indicator_data:
        typer.echo("No data points found.")
        return

    # Get frequency for date conversion
    frequency = indicator.get("frequency", "M")

    # Convert dates to standard format and create mapping
    date_mapping = {}  # {raw_date: standard_date}
    for raw_date in all_raw_dates:
        standard_date = _convert_date_to_standard(raw_date, frequency)
        date_mapping[raw_date] = standard_date

    # Sort dates (newest first, matching the example CSV)
    sorted_raw_dates = sorted(all_raw_dates, key=lambda d: date_mapping[d], reverse=True)
    sorted_indicators = sorted(indicator_data.keys())

    # Determine output filename using "Name (Code).csv" format
    if output:
        output_file = output
    else:
        # Sanitize indicator name for filename (remove invalid chars)
        safe_name = indicator["name"].replace("/", "-").replace("\\", "-")
        output_file = f"{safe_name} ({code}).csv"

    output_path = Path(output_file)

    # Prepare metadata for optional .txt file
    metadata_lines = [
        f"Indicator: {indicator['name']}",
        f"Code: {code}",
        f"Database: {indicator['dbcode']}",
        f"Frequency: {indicator.get('frequency_label', 'Unknown')}",
        f"Time Period: Last {last} periods" if last else "Time Period: All available data",
        f"Downloaded: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]

    # Write CSV in columnar format (Date + indicator columns)
    num_indicators = len(indicator_data)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        # Build header row: Date + full indicator names
        header = ["Date"]
        for ind_code in sorted_indicators:
            header.append(indicator_names[ind_code])
        writer.writerow(header)

        # Write data rows (one per date)
        for raw_date in sorted_raw_dates:
            standard_date = date_mapping[raw_date]
            row = [standard_date]
            for ind_code in sorted_indicators:
                value = indicator_data[ind_code].get(raw_date, "")
                row.append(value)
            writer.writerow(row)

    total_points = sum(len(dates) for dates in indicator_data.values())
    typer.echo(
        f"✓ Saved {num_indicators} indicator(s) × {len(sorted_raw_dates)} periods ({total_points} data points)"
    )
    typer.echo(f"  CSV: {output_path}")

    # Save metadata to separate .txt file
    metadata_file = output_path.with_suffix(".txt")
    with open(metadata_file, "w", encoding="utf-8") as f:
        f.write("\n".join(metadata_lines))
    typer.echo(f"  Metadata: {metadata_file}")


def main():
    """Main CLI entry point."""
    app()


if __name__ == "__main__":
    app()
