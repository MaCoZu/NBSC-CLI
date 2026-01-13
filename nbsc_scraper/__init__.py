"""
NBSC Scraper - A tool for downloading Chinese National Bureau of Statistics data

This package provides a CLI and API for searching and downloading economic
indicators from the National Bureau of Statistics of China (NBSC).
"""

__version__ = "0.1.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

# Import main classes for easier access
from .core.api import NBSCAPIClient
from .core.catalog import CatalogManager

__all__ = ["NBSCAPIClient", "CatalogManager"]
