"""
Constants for NBSC Scraper

Contains database codes, frequencies, and other constant values used
throughout the package.
"""

# Database metadata - frequencies, descriptions, and types
DB_METADATA = {
    "hgyd": {"frequency": "M", "description": "Macro Monthly", "type": "macro"},
    "hgjd": {"frequency": "Q", "description": "Macro Quarterly", "type": "macro"},
    "hgnd": {"frequency": "A", "description": "Macro Annual", "type": "macro"},
    "fsyd": {
        "frequency": "M",
        "description": "Provincial Monthly",
        "type": "provincial",
    },
    "fsjd": {
        "frequency": "Q",
        "description": "Provincial Quarterly",
        "type": "provincial",
    },
    "fsnd": {
        "frequency": "A",
        "description": "Provincial Annual",
        "type": "provincial",
    },
    "csyd": {"frequency": "M", "description": "City Monthly", "type": "city"},
    "csjd": {"frequency": "Q", "description": "City Quarterly", "type": "city"},
    "csnd": {"frequency": "A", "description": "City Annual", "type": "city"},
}

# Simplified frequency mapping (for backward compatibility)
DB_FREQUENCY = {dbcode: meta["frequency"] for dbcode, meta in DB_METADATA.items()}

# Human-readable frequency labels
FREQUENCY_LABELS = {
    "M": "Monthly",
    "Q": "Quarterly",
    "A": "Annual",
    "Unknown": "Unknown",
}

# Default database codes for quick access
DEFAULT_DATABASES = ["hgyd", "hgjd", "hgnd"]  # Macro data (monthly, quarterly, annual)

# API related constants
API_BASE_URL = "https://data.stats.gov.cn/easyquery.htm"
DEFAULT_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
