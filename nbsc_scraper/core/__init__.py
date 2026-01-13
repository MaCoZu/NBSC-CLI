"""
Core modules for NBSC Scraper

This package contains the core functionality:
- api: API client for communicating with NBSC
- catalog: Catalog management (building, searching, updating)
"""

from .api import NBSCAPIClient, NBSCAPIError
from .catalog import CatalogError, CatalogManager

__all__ = ["NBSCAPIClient", "NBSCAPIError", "CatalogManager", "CatalogError"]
