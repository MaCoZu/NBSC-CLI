"""Data loading utilities for converting NBSC data to pandas DataFrames."""

from typing import Optional

import pandas as pd

from .api import NBSCClient, NBSCError
from .catalog import Catalog


def load_data(
    code: str,
    last_n: Optional[int] = None,
    catalog_dir: str = "data",
) -> pd.DataFrame:
    """Load NBSC indicator data as a pandas DataFrame.

    Args:
        code: Indicator code (e.g., "A0101", "A0B01")
        last_n: Number of recent periods to fetch (e.g., 12, 36, 60).
                If None, fetches all available data.
        catalog_dir: Directory containing the catalog (default: "data")

    Returns:
        DataFrame with DatetimeIndex and columns for each sub-indicator.
        Column names include the indicator name and unit if available.

    Raises:
        ValueError: If indicator not found or is a parent category
        NBSCError: If API request fails

    Example:
        >>> df = load_data("A0101", last_n=12)
        >>> print(df.head())
                    Consumer Price Index (%)  ...
        2025-01-01                    100.3  ...
        2025-02-01                    100.7  ...
    """
    # Load catalog to get metadata
    catalog = Catalog(catalog_dir=catalog_dir)
    if not catalog.load():
        raise ValueError(
            f"Catalog not found in '{catalog_dir}'. Run 'nbsc build' first."
        )

    # Get indicator metadata
    indicator = catalog.get(code)
    if not indicator:
        raise ValueError(f"Indicator '{code}' not found in catalog.")

    # Validate it's a leaf node (dataset), not a parent
    if indicator.get("is_parent", False):
        raise ValueError(
            f"'{code}' is a category, not a dataset. "
            f"Use catalog.get_children('{code}') to find datasets."
        )

    # Query data from API
    with NBSCClient() as client:
        data = client.query_data(
            indicator["dbcode"],
            code,
            last_n=last_n,
        )

    # Extract data nodes
    datanodes = data.get("returndata", {}).get("datanodes", [])
    if not datanodes:
        raise ValueError(f"No data available for indicator '{code}'.")

    # Extract indicator names from metadata
    indicator_names = _extract_indicator_names(data)

    # Parse data nodes
    indicator_data, all_dates = _parse_datanodes(datanodes)

    if not indicator_data:
        raise ValueError(f"No valid data points found for indicator '{code}'.")

    # Get frequency for date conversion
    frequency = indicator.get("frequency", "M")

    # Convert to DataFrame
    df = _build_dataframe(indicator_data, all_dates, indicator_names, frequency)

    return df


def _extract_indicator_names(data: dict) -> dict[str, str]:
    """Extract indicator names from API response metadata.

    Args:
        data: API response dictionary

    Returns:
        Dictionary mapping indicator codes to full names with units
    """
    indicator_names = {}
    wdnodes = data.get("returndata", {}).get("wdnodes", [])

    for wdnode_group in wdnodes:
        if wdnode_group.get("wdcode") == "zb":  # Indicator dimension
            nodes = wdnode_group.get("nodes", [])
            for node in nodes:
                code = node.get("code", "")
                name = node.get("name", "")
                unit = node.get("unit", "")
                full_name = f"{name} ({unit})" if unit else name
                indicator_names[code] = full_name

    return indicator_names


def _parse_datanodes(datanodes: list) -> tuple[dict, set]:
    """Parse data nodes from API response.

    Args:
        datanodes: List of data node dictionaries

    Returns:
        Tuple of (indicator_data, all_dates) where:
        - indicator_data: {indicator_code: {raw_date: value}}
        - all_dates: Set of all raw date strings
    """
    indicator_data = {}
    all_dates = set()

    for node in datanodes:
        wds = node.get("wds", [])
        value_data = node.get("data", {})

        # Extract indicator code and date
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

        # Store data point
        if indicator_code not in indicator_data:
            indicator_data[indicator_code] = {}
        indicator_data[indicator_code][raw_date] = value
        all_dates.add(raw_date)

    return indicator_data, all_dates


def _build_dataframe(
    indicator_data: dict,
    all_dates: set,
    indicator_names: dict,
    frequency: str,
) -> pd.DataFrame:
    """Build pandas DataFrame from parsed data.

    Args:
        indicator_data: Dictionary of {indicator_code: {raw_date: value}}
        all_dates: Set of all raw date strings
        indicator_names: Dictionary of {indicator_code: full_name}
        frequency: Frequency code ("M", "Q", or "A")

    Returns:
        DataFrame with DatetimeIndex and columns for each indicator
    """
    # Convert dates to standard format
    date_mapping = {}
    for raw_date in all_dates:
        standard_date = _convert_date(raw_date, frequency)
        date_mapping[raw_date] = standard_date

    # Sort dates
    sorted_dates = sorted(date_mapping.values())

    # Build DataFrame data
    df_data = {}
    for indicator_code, date_values in indicator_data.items():
        # Get column name (use full name if available)
        col_name = indicator_names.get(indicator_code, indicator_code)

        # Create series with standard dates
        series_data = {}
        for raw_date, value in date_values.items():
            standard_date = date_mapping[raw_date]
            # Convert value to float if possible
            try:
                series_data[standard_date] = float(value)
            except (ValueError, TypeError):
                series_data[standard_date] = value

        df_data[col_name] = pd.Series(series_data)

    # Create DataFrame with DatetimeIndex
    df = pd.DataFrame(df_data)
    df.index = pd.to_datetime(df.index)
    df.sort_index(inplace=True)

    return df


def _convert_date(date_str: str, frequency: str) -> str:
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
            # Quarterly: "2025D" -> "2025-10-01" (A=Q1, B=Q2, C=Q3, D=Q4)
            if len(date_str) >= 5:
                year = date_str[:4]
                quarter_code = date_str[4]
                quarter_map = {"A": "01", "B": "04", "C": "07", "D": "10"}
                month = quarter_map.get(quarter_code, "01")
                return f"{year}-{month}-01"
        elif frequency == "A":
            # Annual: "2025" -> "2025-01-01"
            return f"{date_str[:4]}-01-01"
    except (IndexError, ValueError):
        pass

    # Fallback: return as-is
    return date_str
