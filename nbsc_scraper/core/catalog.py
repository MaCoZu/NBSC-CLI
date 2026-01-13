"""
NBSC Catalog Manager

This module manages the catalog of NBSC indicators - building, updating,
searching, and caching the catalog.

Why do we need a Catalog Manager?
==================================

The NBSC API has thousands of indicators organized in a hierarchy.
Without a catalog:
- You'd need to make hundreds of API calls to explore indicators
- Searching would be slow (hitting the API each time)
- No way to browse offline
- Can't do fuzzy searches or advanced filtering

With a Catalog Manager:
- Build catalog once, use it many times (cached locally)
- Lightning-fast searches (no API calls needed)
- Incremental updates (only fetch what changed)
- Structured data with frequency info built-in
- Support for multiple search strategies

Architecture:
=============

1. **CatalogManager Class**: Main interface for all catalog operations
   - Separates concerns: API interactions vs. local operations
   - Manages state: loaded catalog, cache, search index
   - Coordinates: API client, storage, search

2. **Building Strategy**: Recursive tree traversal
   - Start at root nodes for each database
   - Recursively fetch children for parent nodes
   - Store metadata: frequency, depth, last_updated
   - Smart rate limiting to avoid overwhelming API

3. **Caching Strategy**: Two-tier cache
   - Raw catalog: Full nested structure (pickle)
   - Flat index: Optimized for search (pickle)
   - Invalidation: Based on timestamp comparison

4. **Search Strategy**: Pre-flattened index
   - Flatten hierarchical data into list at load time
   - Search is O(n) linear scan (fast for thousands of items)
   - Support field-specific searches (name, id, dbcode)
   - Case-insensitive matching

5. **Update Strategy**: Incremental
   - Load existing catalog
   - Only fetch databases that need updating
   - Merge new data with existing
   - Preserve data if fetch fails (graceful degradation)

Data Model:
===========

Catalog structure:
{
    "dbcode1": {
        "indicator_id": {
            "id": "A0B01",
            "name": "Manufacturing PMI",
            "dbcode": "hgyd",
            "frequency": "M",  # M=Monthly, Q=Quarterly, A=Annual
            "is_parent": False,
            "depth": 2,
            "pid": "A0B",
            "last_updated": "2024-01-12T20:00:00"
        },
        ...
    },
    ...
}

Flat index (for search):
[
    {"id": "A0B01", "name": "Manufacturing PMI", "dbcode": "hgyd", "frequency": "M", ...},
    {"id": "A0B02", "name": "Non-Manufacturing PMI", "dbcode": "hgyd", "frequency": "M", ...},
    ...
]

"""

import logging
import pickle
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..utils.constants import DB_METADATA
from .api import NBSCAPIClient

logger = logging.getLogger(__name__)


class CatalogError(Exception):
    """Base exception for catalog errors"""

    pass


class CatalogNotFoundError(CatalogError):
    """Raised when catalog file is not found"""

    pass


class CatalogManager:
    """
    Manages the NBSC indicator catalog.

    This class provides a high-level interface for building, loading, searching,
    and updating the catalog of NBSC indicators. It handles caching, incremental
    updates, and provides fast search capabilities.

    The catalog is stored in two formats:
    1. Full catalog (nested structure) - for completeness
    2. Flat index - for fast searching

    Attributes:
        catalog_path: Path to the main catalog file
        api_client: NBSC API client instance
        catalog: The loaded catalog (nested structure)
        flat_index: Flattened catalog for fast searching

    Example:
        >>> manager = CatalogManager()
        >>>
        >>> # Build catalog (first time or full rebuild)
        >>> manager.build(databases=["hgyd"])
        >>>
        >>> # Load existing catalog
        >>> manager.load()
        >>>
        >>> # Search
        >>> results = manager.search("manufacturing")
        >>>
        >>> # Update (incremental)
        >>> manager.update(databases=["hgyd"])
    """

    def __init__(
        self,
        catalog_path: str = "all_indices.pkl",
        api_client: Optional[NBSCAPIClient] = None,
    ):
        """
        Initialize the catalog manager.

        Args:
            catalog_path: Path to the catalog pickle file
            api_client: Optional API client (will create one if not provided)
        """
        self.catalog_path = Path(catalog_path)
        self.api_client = api_client or NBSCAPIClient()
        self._owns_client = api_client is None  # Track if we created the client

        # Initialize empty catalog and index
        self.catalog: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self.flat_index: List[Dict[str, Any]] = []

        logger.info(f"Initialized CatalogManager with catalog_path={catalog_path}")

    def _collect_indicators_recursive(
        self,
        dbcode: str,
        node_id: str = "zb",
        depth: int = 0,
        max_depth: int = 10,
        results: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """
        Recursively collect indicators from the API.

        This is the core of the catalog building process. It:
        1. Fetches nodes from the API for a given node_id
        2. Stores each node with metadata (frequency, depth, etc.)
        3. Recursively fetches children for parent nodes
        4. Respects max_depth to prevent infinite loops

        Why recursive?
        - The API returns hierarchical data
        - We need to traverse the entire tree
        - Recursion naturally matches the tree structure

        Args:
            dbcode: Database code to query
            node_id: Current node ID being fetched
            depth: Current recursion depth
            max_depth: Maximum depth to traverse
            results: Dictionary to accumulate results (modified in place)

        Returns:
            Dictionary of indicators keyed by indicator ID
        """
        if results is None:
            results = {}

        # Safety check: prevent infinite recursion
        if depth > max_depth:
            logger.warning(f"Max depth {max_depth} reached at node {node_id}")
            return results

        # Get frequency from database code
        frequency = DB_METADATA.get(dbcode, {}).get("frequency", "Unknown")

        try:
            # Fetch nodes from API
            logger.debug(f"Fetching tree: dbcode={dbcode}, node_id={node_id}, depth={depth}")
            nodes = self.api_client.get_tree(dbcode=dbcode, node_id=node_id)

            logger.info(f"{'  ' * depth}└─ {node_id}: {len(nodes)} nodes")

            # Process each node
            for node in nodes:
                indicator_id = node.get("id")
                if not indicator_id:
                    logger.warning(f"Node missing 'id' field, skipping: {node}")
                    continue

                is_parent = node.get("isParent", False)

                # Store node with metadata
                results[indicator_id] = {
                    "id": indicator_id,
                    "name": node.get("name", ""),
                    "dbcode": dbcode,
                    "frequency": frequency,
                    "is_parent": is_parent,
                    "depth": depth,
                    "pid": node.get("pid", ""),
                    "last_updated": datetime.now().isoformat(),
                }

                # Recurse into parent nodes (they have children)
                if is_parent:
                    self._collect_indicators_recursive(
                        dbcode=dbcode,
                        node_id=indicator_id,
                        depth=depth + 1,
                        max_depth=max_depth,
                        results=results,
                    )

        except Exception as e:
            logger.error(f"Error fetching indicators for {dbcode}/{node_id}: {e}")
            # Don't raise - allow partial success

        return results

    def build(
        self,
        databases: Optional[List[str]] = None,
        max_depth: int = 10,
        save: bool = True,
    ) -> Dict[str, int]:
        """
        Build the catalog from scratch by querying the API.

        This is typically done once when first setting up, or when doing
        a full rebuild. For updates, use update() instead.

        Process:
        1. For each database, recursively fetch all indicators
        2. Store in nested structure: {dbcode: {indicator_id: {...}}}
        3. Save to disk (if save=True)
        4. Build flat index for searching

        Args:
            databases: List of database codes to build. If None, builds all.
            max_depth: Maximum recursion depth for tree traversal
            save: Whether to save the catalog to disk after building

        Returns:
            Dictionary with counts per database: {"hgyd": 1234, "hgjd": 567, ...}

        Example:
            >>> manager = CatalogManager()
            >>> counts = manager.build(databases=["hgyd", "hgjd"])
            >>> print(f"Built catalog with {sum(counts.values())} indicators")
        """
        if databases is None:
            databases = list(DB_METADATA.keys())

        logger.info(f"Building catalog for databases: {databases}")

        # Clear existing catalog
        self.catalog = {}
        counts = {}

        # Build catalog for each database
        for dbcode in databases:
            if dbcode not in DB_METADATA:
                logger.warning(f"Unknown database code: {dbcode}, skipping")
                continue

            meta = DB_METADATA[dbcode]
            logger.info(
                f"\n{'=' * 70}\n"
                f"Building: {dbcode} - {meta['description']} ({meta['frequency']})\n"
                f"{'=' * 70}"
            )

            start_time = time.time()

            try:
                # Recursively collect all indicators
                indicators = self._collect_indicators_recursive(
                    dbcode=dbcode,
                    node_id="zb",
                    depth=0,
                    max_depth=max_depth,
                )

                self.catalog[dbcode] = indicators
                counts[dbcode] = len(indicators)

                elapsed = time.time() - start_time
                logger.info(f"✓ {dbcode}: {len(indicators)} indicators (took {elapsed:.1f}s)")

            except Exception as e:
                logger.error(f"✗ {dbcode}: Failed to build - {e}")
                counts[dbcode] = 0

        # Build flat index for searching
        self._build_flat_index()

        # Save to disk
        if save:
            self.save()

        total = sum(counts.values())
        logger.info(f"\n{'=' * 70}\nCatalog built: {total} total indicators\n{'=' * 70}")

        return counts

    def update(
        self,
        databases: Optional[List[str]] = None,
        max_depth: int = 10,
    ) -> Dict[str, int]:
        """
        Incrementally update the catalog.

        This loads the existing catalog and only updates specified databases.
        It's faster than a full rebuild and preserves data if updates fail.

        Process:
        1. Load existing catalog
        2. For each database to update:
           - Fetch fresh data from API
           - Replace that database's data in catalog
           - Keep existing data if fetch fails
        3. Save updated catalog
        4. Rebuild flat index

        Args:
            databases: List of databases to update. If None, updates all.
            max_depth: Maximum recursion depth

        Returns:
            Dictionary with updated counts per database

        Example:
            >>> manager = CatalogManager()
            >>> counts = manager.update(databases=["hgyd"])  # Only update monthly macro
        """
        # Load existing catalog first
        try:
            self.load()
            logger.info("Loaded existing catalog for incremental update")
        except CatalogNotFoundError:
            logger.warning("No existing catalog found, doing full build")
            return self.build(databases=databases, max_depth=max_depth)

        if databases is None:
            databases = list(self.catalog.keys()) or list(DB_METADATA.keys())

        logger.info(f"Updating catalog for databases: {databases}")

        counts = {}

        # Update each database
        for dbcode in databases:
            if dbcode not in DB_METADATA:
                logger.warning(f"Unknown database code: {dbcode}, skipping")
                continue

            logger.info(f"Updating {dbcode}...")

            try:
                # Fetch fresh data
                indicators = self._collect_indicators_recursive(
                    dbcode=dbcode,
                    node_id="zb",
                    depth=0,
                    max_depth=max_depth,
                )

                # Update catalog
                self.catalog[dbcode] = indicators
                counts[dbcode] = len(indicators)

                logger.info(f"✓ {dbcode}: Updated {len(indicators)} indicators")

            except Exception as e:
                logger.error(f"✗ {dbcode}: Update failed - {e}")
                # Keep existing data
                counts[dbcode] = len(self.catalog.get(dbcode, {}))
                logger.info(f"  Kept {counts[dbcode]} existing indicators")

        # Rebuild flat index and save
        self._build_flat_index()
        self.save()

        return counts

    def _build_flat_index(self):
        """
        Build a flattened index for fast searching.

        Why flatten?
        - The catalog is nested: {dbcode: {id: {...}}}
        - Searching nested structures is slow and complex
        - A flat list is fast to scan and simple to search

        The flat index is a list where each item contains all
        relevant fields for an indicator. This makes searching O(n)
        where n is the number of indicators (typically a few thousand).

        This is called after building or updating the catalog.
        """
        logger.info("Building flat search index...")

        self.flat_index = []

        for dbcode, indicators in self.catalog.items():
            for indicator_id, data in indicators.items():
                self.flat_index.append(
                    {
                        "id": data.get("id", indicator_id),
                        "name": data.get("name", ""),
                        "dbcode": data.get("dbcode", dbcode),
                        "frequency": data.get("frequency", "Unknown"),
                        "is_parent": data.get("is_parent", False),
                        "depth": data.get("depth", 0),
                        "pid": data.get("pid", ""),
                    }
                )

        logger.info(f"Built flat index with {len(self.flat_index)} indicators")

    def save(self, path: Optional[Path] = None):
        """
        Save the catalog to disk.

        Saves both:
        1. Full catalog (nested structure)
        2. Flat index (for fast loading)

        Uses pickle for speed and to preserve Python objects.

        Args:
            path: Optional custom path. If None, uses self.catalog_path
        """
        save_path = path or self.catalog_path

        # Save full catalog
        logger.info(f"Saving catalog to {save_path}")
        with open(save_path, "wb") as f:
            pickle.dump(self.catalog, f, protocol=pickle.HIGHEST_PROTOCOL)

        # Save flat index (for fast search loading)
        cache_path = save_path.with_suffix(".flat.pkl")
        logger.info(f"Saving flat index to {cache_path}")
        with open(cache_path, "wb") as f:
            pickle.dump(self.flat_index, f, protocol=pickle.HIGHEST_PROTOCOL)

        file_size = save_path.stat().st_size / 1024 / 1024
        logger.info(f"✓ Saved catalog ({file_size:.2f} MB)")

    def load(self, path: Optional[Path] = None) -> bool:
        """
        Load the catalog from disk.

        Smart loading:
        1. Try to load flat index (fast) if it exists and is newer
        2. Otherwise load full catalog and build flat index

        Args:
            path: Optional custom path. If None, uses self.catalog_path

        Returns:
            True if loaded successfully

        Raises:
            CatalogNotFoundError: If catalog file doesn't exist
        """
        load_path = path or self.catalog_path

        if not load_path.exists():
            raise CatalogNotFoundError(f"Catalog not found: {load_path}")

        cache_path = load_path.with_suffix(".flat.pkl")

        # Try loading flat index first (faster)
        if cache_path.exists():
            cache_time = cache_path.stat().st_mtime
            catalog_time = load_path.stat().st_mtime

            if cache_time >= catalog_time:
                logger.info(f"Loading cached flat index from {cache_path}")
                with open(cache_path, "rb") as f:
                    self.flat_index = pickle.load(f)
                logger.info(f"✓ Loaded {len(self.flat_index)} indicators from cache")
                return True

        # Load full catalog and build flat index
        logger.info(f"Loading catalog from {load_path}")
        with open(load_path, "rb") as f:
            self.catalog = pickle.load(f)

        # Build flat index
        self._build_flat_index()

        # Save flat index for next time
        with open(cache_path, "wb") as f:
            pickle.dump(self.flat_index, f, protocol=pickle.HIGHEST_PROTOCOL)

        return True

    def search(
        self,
        query: str,
        field: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search the catalog for indicators matching the query.

        Search is case-insensitive and uses substring matching.

        Search strategies:
        - No field specified: Search name, id, and dbcode
        - Field specified: Only search that field (faster)

        Args:
            query: Search string (case-insensitive)
            field: Optional field to search ('name', 'id', 'dbcode')
            limit: Optional maximum number of results

        Returns:
            List of matching indicators

        Example:
            >>> manager = CatalogManager()
            >>> manager.load()
            >>>
            >>> # Search all fields
            >>> results = manager.search("manufacturing")
            >>>
            >>> # Search specific field
            >>> results = manager.search("A0B", field="id")
            >>>
            >>> # Limit results
            >>> results = manager.search("index", limit=10)
        """
        if not self.flat_index:
            logger.warning("Catalog not loaded. Loading now...")
            self.load()

        query_lower = query.lower()
        results = []

        for indicator in self.flat_index:
            # Field-specific search
            if field:
                if field not in indicator:
                    continue
                if query_lower in str(indicator[field]).lower():
                    results.append(indicator)
            # Search all relevant fields
            else:
                name = indicator.get("name", "").lower()
                id_code = indicator.get("id", "").lower()
                dbcode = indicator.get("dbcode", "").lower()

                if query_lower in name or query_lower in id_code or query_lower in dbcode:
                    results.append(indicator)

            # Apply limit if specified
            if limit and len(results) >= limit:
                break

        logger.info(f"Search '{query}' (field={field}): {len(results)} results")
        return results

    def get_indicator(
        self, indicator_id: str, dbcode: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get a specific indicator by ID.

        Args:
            indicator_id: The indicator ID to retrieve
            dbcode: Optional database code (faster if provided)

        Returns:
            Indicator dictionary or None if not found
        """
        if dbcode and dbcode in self.catalog:
            return self.catalog[dbcode].get(indicator_id)

        # Search all databases
        for db_indicators in self.catalog.values():
            if indicator_id in db_indicators:
                return db_indicators[indicator_id]

        return None

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about the catalog.

        Returns:
            Dictionary with catalog statistics
        """
        total_indicators = len(self.flat_index)
        databases = list(self.catalog.keys())

        # Count by database
        by_database = {db: len(indicators) for db, indicators in self.catalog.items()}

        # Count by frequency
        by_frequency = {}
        for indicator in self.flat_index:
            freq = indicator.get("frequency", "Unknown")
            by_frequency[freq] = by_frequency.get(freq, 0) + 1

        # Count parents vs. leaves
        parents = sum(1 for ind in self.flat_index if ind.get("is_parent", False))
        leaves = total_indicators - parents

        return {
            "total_indicators": total_indicators,
            "databases": databases,
            "database_counts": by_database,
            "frequency_counts": by_frequency,
            "parent_nodes": parents,
            "leaf_nodes": leaves,
        }

    def close(self):
        """Clean up resources (close API client if we own it)."""
        if self._owns_client and self.api_client:
            self.api_client.close()

    def __enter__(self):
        """Context manager support."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.close()
        return False


# Convenience functions for simple use cases


def build_catalog(
    databases: Optional[List[str]] = None,
    catalog_path: str = "all_indices.pkl",
) -> CatalogManager:
    """
    Convenience function to build a catalog.

    Args:
        databases: List of databases to build
        catalog_path: Path to save catalog

    Returns:
        CatalogManager instance with built catalog
    """
    manager = CatalogManager(catalog_path=catalog_path)
    manager.build(databases=databases)
    return manager


def load_catalog(catalog_path: str = "all_indices.pkl") -> CatalogManager:
    """
    Convenience function to load an existing catalog.

    Args:
        catalog_path: Path to catalog file

    Returns:
        CatalogManager instance with loaded catalog
    """
    manager = CatalogManager(catalog_path=catalog_path)
    manager.load()
    return manager
