"""Catalog builder and search for NBSC indicators."""

import json
import pickle
from datetime import datetime
from pathlib import Path
from typing import Optional

from .api import NBSCClient


# National databases with English names
DATABASES = {
    # National
    "hgyd": {"name": "National Monthly", "frequency": "M"},
    "hgjd": {"name": "National Quarterly", "frequency": "Q"},
    "hgnd": {"name": "National Annual", "frequency": "A"},
    # Provincial
    "fsyd": {"name": "Provincial Monthly", "frequency": "M"},
    "fsjd": {"name": "Provincial Quarterly", "frequency": "Q"},
    "fsnd": {"name": "Provincial Annual", "frequency": "A"},
    # City
    "csyd": {"name": "City Monthly", "frequency": "M"},
    "csjd": {"name": "City Quarterly", "frequency": "Q"},
    "csnd": {"name": "City Annual", "frequency": "A"},
}


class Catalog:
    """Manages NBSC indicator catalog - building, loading, and searching.

    Example:
        catalog = Catalog()
        catalog.build()  # Build catalog from API
        results = catalog.search("gdp")
        indicator = catalog.get("A0101")
    """

    def __init__(self, catalog_dir: Path = Path("data")):
        """Initialize catalog.

        Args:
            catalog_dir: Directory to store catalog files (default: ./data)
        """
        self.catalog_dir = Path(catalog_dir)
        self.catalog_dir.mkdir(exist_ok=True)
        self.catalog_file = self.catalog_dir / "catalog.pkl"
        self.catalog_json = self.catalog_dir / "catalog.json"
        self.indicators: list[dict] = []

    def build(self, max_depth: int = 10):
        """Build catalog by fetching all indicators from NBSC API.

        Args:
            max_depth: Maximum tree depth to traverse (default: 10)
        """
        print("Building NBSC indicator catalog...")
        print(f"Databases: {', '.join(DATABASES.keys())}")
        print()

        with NBSCClient() as client:
            db_count = len(DATABASES)
            for idx, (dbcode, metadata) in enumerate(DATABASES.items(), 1):
                print(
                    f"[{idx}/{db_count}] Fetching {metadata['name']} ({dbcode})...",
                    end=" ",
                    flush=True,
                )
                nodes = self._traverse_tree(client, dbcode, "zb", 0, max_depth, parent_code="root")
                print(f"✓ {len(nodes)} nodes")

                # Add to catalog
                for node in nodes:
                    node["frequency"] = metadata["frequency"]
                    node["frequency_label"] = self._frequency_label(metadata["frequency"])
                    self.indicators.append(node)

        # Save catalog
        print()
        print(f"Total indicators: {len(self.indicators)}")
        self._save()
        print(f"✓ Catalog saved to {self.catalog_dir}/")

    def _traverse_tree(
        self,
        client: NBSCClient,
        dbcode: str,
        node_id: str,
        depth: int,
        max_depth: int,
        parent_code: str = "root",
    ) -> list[dict]:
        """Recursively traverse indicator tree.

        Args:
            client: API client
            dbcode: Database code
            node_id: Current node ID
            depth: Current depth
            max_depth: Maximum depth to traverse
            parent_code: Parent node code (default: "root")

        Returns:
            List of all nodes (parents and leaves) found
        """
        if depth > max_depth:
            return []

        indicators = []

        try:
            nodes = client.get_tree(dbcode, node_id)
        except Exception:
            return []

        for node in nodes:
            # Create indicator record with hierarchy metadata
            is_parent = node.get("isParent", False)
            indicator = {
                "code": node.get("id", ""),
                "name": node.get("name", ""),
                "dbcode": dbcode,
                "is_parent": is_parent,
                "parent_id": parent_code,
                "depth": depth,
            }

            # Store ALL nodes (both parents and leaves)
            indicators.append(indicator)

            # If it's a parent node, recurse into children
            if is_parent:
                child_indicators = self._traverse_tree(
                    client, dbcode, node.get("id"), depth + 1, max_depth, parent_code=node.get("id")
                )
                indicators.extend(child_indicators)

        return indicators

    def _frequency_label(self, freq: str) -> str:
        """Convert frequency code to label."""
        labels = {"M": "Monthly", "Q": "Quarterly", "A": "Annual"}
        return labels.get(freq, freq)

    def _save(self):
        """Save catalog to pickle and JSON."""
        # Save as pickle for fast loading
        with open(self.catalog_file, "wb") as f:
            pickle.dump(self.indicators, f)

        # Save as JSON for readability
        with open(self.catalog_json, "w", encoding="utf-8") as f:
            json.dump(self.indicators, f, ensure_ascii=False, indent=2)

    def load(self) -> bool:
        """Load catalog from disk.

        Returns:
            True if loaded successfully, False if catalog doesn't exist
        """
        if not self.catalog_file.exists():
            return False

        with open(self.catalog_file, "rb") as f:
            self.indicators = pickle.load(f)
        return True

    def search(self, query: str, limit: int = 50) -> list[dict]:
        """Search indicators by name or code.

        Args:
            query: Search term (case-insensitive)
            limit: Maximum results to return (default: 50)

        Returns:
            List of matching indicators
        """
        if not self.indicators:
            return []

        query = query.lower()
        results = []

        for indicator in self.indicators:
            # Search in name and code
            if query in indicator["name"].lower() or query in indicator["code"].lower():
                results.append(indicator)
                if len(results) >= limit:
                    break

        return results

    def get(self, code: str) -> Optional[dict]:
        """Get indicator by code.

        Args:
            code: Indicator code (e.g., "A0101")

        Returns:
            Indicator dict or None if not found
        """
        for indicator in self.indicators:
            if indicator["code"] == code:
                return indicator
        return None

    def get_children(self, parent_code: str) -> list[dict]:
        """Get immediate children of a parent node.

        Args:
            parent_code: Parent node code

        Returns:
            List of child indicators
        """
        return [ind for ind in self.indicators if ind.get("parent_id") == parent_code]

    def get_root_nodes(self) -> list[dict]:
        """Get root level nodes (parent_id='root').

        Returns:
            List of root indicators
        """
        return self.get_children("root")

    def stats(self) -> dict:
        """Get catalog statistics.

        Returns:
            Dictionary with counts by database and frequency
        """
        if not self.indicators:
            return {}

        stats = {"total": len(self.indicators), "by_database": {}, "by_frequency": {}}

        for indicator in self.indicators:
            # Count by database
            db = indicator["dbcode"]
            stats["by_database"][db] = stats["by_database"].get(db, 0) + 1

            # Count by frequency
            freq = indicator.get("frequency_label", "Unknown")
            stats["by_frequency"][freq] = stats["by_frequency"].get(freq, 0) + 1

        return stats
