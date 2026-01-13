"""
NBSC API Client

This module provides a centralized client for interacting with the
National Bureau of Statistics of China (NBSC) API.

Why use an API Client class instead of scattered requests?
==========================================================

1. **Single Source of Truth**: All API interactions happen in ONE place
   - Easy to update if API changes
   - No hunting through code for API calls
   - Consistent error handling everywhere

2. **Connection Reuse**: Uses requests.Session() for connection pooling
   - Faster: Reuses TCP connections
   - Efficient: Reduces overhead of creating new connections
   - Better: Handles cookies and headers automatically

3. **Centralized Configuration**:
   - Base URL in one place
   - Timeout settings consistent
   - Headers (User-Agent, Referer) standardized
   - Easy to add API keys or authentication later

4. **Better Error Handling**:
   - Consistent retry logic
   - Rate limiting in one place
   - Network errors handled uniformly
   - Helpful error messages

5. **Testability**:
   - Easy to mock for unit tests
   - Can create test fixtures
   - Separation of concerns (API logic vs business logic)

6. **Maintainability**:
   - When NBSC changes their API, update ONE file
   - Clear interface: method names describe what they do
   - Type hints make it clear what goes in/out
   - Docstrings explain each endpoint

7. **Performance Optimizations**:
   - Can add caching layer easily
   - Rate limiting prevents API abuse
   - Connection pooling speeds up multiple requests
   - Can add async support later without changing calling code

8. **Monitoring & Debugging**:
   - Log all API calls in one place
   - Track success/failure rates
   - Measure response times
   - Easy to add metrics

Example of the problem without API Client:
------------------------------------------
# Scattered across 5 different files:
response = requests.get(url, params=params, headers=headers, timeout=30)
response = requests.get(url, params=params)  # Oops, forgot headers
response = requests.get(url, params=params, timeout=10)  # Different timeout!

With API Client:
---------------
client = NBSCAPIClient()
data = client.get_tree(dbcode="hgyd")  # Consistent, clear, tested

"""

import logging
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class NBSCAPIError(Exception):
    """Base exception for NBSC API errors"""

    pass


class NBSCConnectionError(NBSCAPIError):
    """Raised when connection to API fails"""

    pass


class NBSCTimeoutError(NBSCAPIError):
    """Raised when API request times out"""

    pass


class NBSCRateLimitError(NBSCAPIError):
    """Raised when rate limit is exceeded"""

    pass


class NBSCAPIClient:
    """
    Client for interacting with the National Bureau of Statistics of China API.

    This class provides a high-level interface for making requests to the NBSC
    API endpoints. It handles connection pooling, retries, rate limiting, and
    error handling automatically.

    Attributes:
        base_url: The base URL for the NBSC API
        timeout: Default timeout for requests in seconds
        session: Requests session with connection pooling

    Example:
        >>> client = NBSCAPIClient()
        >>> tree = client.get_tree(dbcode="hgyd", node_id="zb")
        >>> print(f"Found {len(tree)} indicators")

        >>> data = client.query_data(
        ...     dbcode="hgyd",
        ...     indicator_id="A0B01",
        ...     time_period="LAST12"
        ... )
    """

    def __init__(
        self,
        base_url: str = "https://data.stats.gov.cn/english/easyquery.htm",
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit_delay: float = 0.1,
    ):
        """
        Initialize the NBSC API client.

        Args:
            base_url: Base URL for the NBSC API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            rate_limit_delay: Delay between requests in seconds (rate limiting)
        """
        self.base_url = base_url
        self.timeout = timeout
        self.rate_limit_delay = rate_limit_delay
        self._last_request_time = 0.0

        # Create session with connection pooling
        self.session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,  # Wait 1, 2, 4 seconds between retries
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # Set default headers
        self.session.headers.update(
            {
                "Accept": "application/json, */*; q=0.01",
                "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
                "Connection": "keep-alive",
                "Origin": "https://data.stats.gov.cn",
                "Referer": "https://data.stats.gov.cn/easyquery.htm",
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
                "X-Requested-With": "XMLHttpRequest",
            }
        )

        logger.info(f"Initialized NBSC API Client with base_url={base_url}")

    def _rate_limit(self):
        """Apply rate limiting to avoid overwhelming the API."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self._last_request_time = time.time()

    def _request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Make a request to the NBSC API with error handling.

        Args:
            method: HTTP method (GET or POST)
            params: Query parameters
            data: POST data

        Returns:
            JSON response as dictionary

        Raises:
            NBSCConnectionError: If connection fails
            NBSCTimeoutError: If request times out
            NBSCAPIError: For other API errors
        """
        self._rate_limit()

        try:
            logger.debug(f"Making {method} request with params={params}")

            if method.upper() == "GET":
                response = self.session.get(
                    self.base_url,
                    params=params,
                    timeout=self.timeout,
                )
            elif method.upper() == "POST":
                response = self.session.post(
                    self.base_url,
                    data=data,
                    timeout=self.timeout,
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.encoding = "utf-8"
            response.raise_for_status()

            logger.debug(f"Request successful: {response.status_code}")

            try:
                return response.json()
            except requests.exceptions.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.debug(f"Response text: {response.text[:500]}")
                raise NBSCAPIError(
                    f"API returned invalid JSON. Response: {response.text[:200]}"
                ) from e

        except requests.exceptions.Timeout as e:
            logger.error(f"Request timeout after {self.timeout}s: {e}")
            raise NBSCTimeoutError(f"Request timed out after {self.timeout} seconds") from e

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {e}")
            raise NBSCConnectionError(f"Failed to connect to NBSC API: {e}") from e

        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                logger.error("Rate limit exceeded")
                raise NBSCRateLimitError("API rate limit exceeded. Please try again later.") from e
            logger.error(f"HTTP error {e.response.status_code}: {e}")
            raise NBSCAPIError(f"API request failed: {e}") from e

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise NBSCAPIError(f"API request failed: {e}") from e

    def get_tree(
        self,
        dbcode: str,
        node_id: str = "zb",
        wdcode: str = "zb",
    ) -> list[dict[str, Any]]:
        """
        Get the indicator tree for a given database and node.

        This endpoint returns a hierarchical list of indicators. Use it to
        explore available indicators and build a catalog.

        Args:
            dbcode: Database code (e.g., 'hgyd', 'hgjd', 'hgnd')
            node_id: Node ID to fetch children for (default: 'zb' for root)
            wdcode: Dimension code (default: 'zb' for indicators)

        Returns:
            List of indicator nodes, each containing:
                - id: Indicator ID
                - name: Indicator name
                - isParent: Whether this node has children
                - dbcode: Database code
                - pid: Parent ID

        Example:
            >>> client = NBSCAPIClient()
            >>> indicators = client.get_tree(dbcode="hgyd")
            >>> for ind in indicators[:3]:
            ...     print(f"{ind['id']}: {ind['name']}")
            A01: Price Index
            A02: Industry
            A03: Energy
        """
        payload = {
            "id": node_id,
            "dbcode": dbcode,
            "wdcode": wdcode,
            "m": "getTree",
        }

        logger.info(f"Fetching tree for dbcode={dbcode}, node_id={node_id}")

        # Need to temporarily set Content-Type header for this POST request
        original_content_type = self.session.headers.get("Content-Type")
        self.session.headers["Content-Type"] = "application/x-www-form-urlencoded"

        try:
            response = self._request("POST", data=payload)
        finally:
            # Restore original Content-Type
            if original_content_type:
                self.session.headers["Content-Type"] = original_content_type
            elif "Content-Type" in self.session.headers:
                del self.session.headers["Content-Type"]

        if not isinstance(response, list):
            logger.warning(f"Expected list response, got {type(response)}")
            return []

        logger.info(f"Retrieved {len(response)} nodes")
        return response

    def query_data(
        self,
        dbcode: str,
        indicator_id: str,
        time_period: str | None = None,
        region_code: str | None = None,
    ) -> dict[str, Any]:
        """
        Query timeseries data for a specific indicator.

        This is the main endpoint for downloading actual data values.

        Args:
            dbcode: Database code (e.g., 'hgyd', 'hgjd', 'hgnd')
            indicator_id: Indicator code (e.g., 'A0B01')
            time_period: Optional time filter ('LAST12', 'LAST36', 'LAST60')
            region_code: Optional region filter for provincial/city data

        Returns:
            Dictionary containing:
                - returncode: Response status code
                - returndata: Data payload containing:
                    - datanodes: List of data points
                    - wdnodes: Dimension metadata

        Example:
            >>> client = NBSCAPIClient()
            >>> data = client.query_data(
            ...     dbcode="hgyd",
            ...     indicator_id="A0B01",
            ...     time_period="LAST12"
            ... )
            >>> datanodes = data['returndata']['datanodes']
            >>> print(f"Downloaded {len(datanodes)} data points")
        """
        import json

        # Build filter conditions
        dfwds = [{"wdcode": "zb", "valuecode": indicator_id}]

        if time_period:
            dfwds.append({"wdcode": "sj", "valuecode": time_period})

        # Build wds (additional filters)
        wds = []
        if region_code:
            wds.append({"wdcode": "reg", "valuecode": region_code})

        params = {
            "m": "QueryData",
            "dbcode": dbcode,
            "rowcode": "zb",
            "colcode": "sj",
            "wds": json.dumps(wds, separators=(",", ":")),
            "dfwds": json.dumps(dfwds, separators=(",", ":")),
        }

        logger.info(
            f"Querying data for indicator={indicator_id}, "
            f"dbcode={dbcode}, time_period={time_period}"
        )

        response = self._request("GET", params=params)

        if "returndata" not in response:
            logger.warning("Response missing 'returndata' field")
        else:
            datanodes = response.get("returndata", {}).get("datanodes", [])
            logger.info(f"Retrieved {len(datanodes)} data points")

        return response

    def close(self):
        """Close the session and clean up resources."""
        self.session.close()
        logger.info("NBSC API Client session closed")

    def __enter__(self):
        """Context manager support."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.close()
        return False


# Convenience function for one-off requests
def get_tree(dbcode: str, node_id: str = "zb") -> list[dict[str, Any]]:
    """
    Convenience function to get indicator tree without creating a client.

    For repeated requests, create a client instance to benefit from
    connection pooling.

    Args:
        dbcode: Database code
        node_id: Node ID to fetch

    Returns:
        List of indicator nodes
    """
    with NBSCAPIClient() as client:
        return client.get_tree(dbcode=dbcode, node_id=node_id)


def query_data(
    dbcode: str,
    indicator_id: str,
    time_period: str | None = None,
) -> dict[str, Any]:
    """
    Convenience function to query data without creating a client.

    Args:
        dbcode: Database code
        indicator_id: Indicator code
        time_period: Optional time filter

    Returns:
        API response dictionary
    """
    with NBSCAPIClient() as client:
        return client.query_data(
            dbcode=dbcode,
            indicator_id=indicator_id,
            time_period=time_period,
        )
