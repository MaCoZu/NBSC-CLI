"""API client for NBSC (National Bureau of Statistics of China)."""

import json
import time
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class NBSCError(Exception):
    """Base exception for NBSC API errors."""


class NBSCClient:
    """Client for interacting with NBSC API.

    Uses connection pooling and automatic retry logic for reliability.

    Example:
        client = NBSCClient()
        nodes = client.get_tree("hgyd", "zb")
        data = client.query_data("hgyd", "A0101", last_n=12)
    """

    BASE_URL = "https://data.stats.gov.cn/english/easyquery.htm"

    def __init__(self, rate_limit: float = 0.1, timeout: int = 10):
        """Initialize client.

        Args:
            rate_limit: Seconds to wait between requests (default: 0.1)
            timeout: Request timeout in seconds (default: 10)
        """
        self.rate_limit = rate_limit
        self.timeout = timeout
        self.last_request_time = 0

        # Setup session with connection pooling and retry logic
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # Set headers
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        })

    def _wait_for_rate_limit(self):
        """Enforce rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit:
            time.sleep(self.rate_limit - elapsed)
        self.last_request_time = time.time()

    def get_tree(self, dbcode: str, node_id: str = "zb") -> list[dict[str, Any]]:
        """Get indicator tree nodes.

        Args:
            dbcode: Database code (e.g., "hgyd", "hgjd", "hgnd")
            node_id: Node ID to fetch (default: "zb" for root)

        Returns:
            List of node dictionaries with keys: id, name, isParent, pid, dbcode, wdcode

        Raises:
            NBSCError: If request fails
        """
        self._wait_for_rate_limit()

        params = {
            "m": "getTree",
            "dbcode": dbcode,
            "wdcode": "zb",
            "id": node_id,
        }

        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            response.encoding = "utf-8"
            return response.json()
        except requests.exceptions.RequestException as e:
            raise NBSCError(f"Failed to fetch tree for {dbcode}/{node_id}: {e}")

    def query_data(
        self,
        dbcode: str,
        indicator_code: str,
        last_n: Optional[int] = None,
    ) -> dict[str, Any]:
        """Query time-series data for an indicator.

        Args:
            dbcode: Database code (e.g., "hgyd", "hgjd", "hgnd")
            indicator_code: Indicator ID (e.g., "A0101")
            last_n: Number of recent periods to fetch (e.g., 12, 36, 60)
                   If None, fetches all available data

        Returns:
            Response dictionary with structure:
            {
                "returndata": {
                    "datanodes": [
                        {"wds": [...], "data": {"data": "value", "strdata": "value"}},
                        ...
                    ]
                }
            }

        Raises:
            NBSCError: If request fails
        """
        self._wait_for_rate_limit()

        # Build filter for indicator
        dfwds = [{"wdcode": "zb", "valuecode": indicator_code}]

        # Add time filter if specified
        if last_n:
            time_code = f"LAST{last_n}"
            dfwds.append({"wdcode": "sj", "valuecode": time_code})

        params = {
            "m": "QueryData",
            "dbcode": dbcode,
            "rowcode": "zb",
            "colcode": "sj",
            "wds": "[]",
            "dfwds": json.dumps(dfwds),
        }

        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            response.encoding = "utf-8"

            # Try to parse JSON
            try:
                return response.json()
            except json.JSONDecodeError as e:
                # Show first 500 chars of response for debugging
                preview = response.text[:500]
                raise NBSCError(
                    f"Failed to parse JSON response for {indicator_code}. "
                    f"Response preview: {preview}"
                )
        except requests.exceptions.RequestException as e:
            raise NBSCError(f"Failed to query data for {indicator_code}: {e}")

    def close(self):
        """Close the session."""
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
