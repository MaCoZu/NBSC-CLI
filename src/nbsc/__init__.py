"""
NBSC Scraper - A minimal tool for downloading data from China's National Bureau of Statistics.

Usage:
    nbsc build              # Build indicator catalog (run once)
    nbsc search "gdp"       # Search for indicators
    nbsc download A0101     # Download time-series data
"""

__version__ = "1.0.0"

from .api import NBSCClient
from .catalog import Catalog
from .data import load_data

__all__ = ["NBSCClient", "Catalog", "load_data"]
