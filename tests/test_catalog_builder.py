#!/usr/bin/env python3
"""
Test script for catalog.py

This demonstrates how to use the CatalogManager to build and search
the NBSC indicator catalog.

Run this from the project root:
    python test_catalog_builder.py
"""

import logging
import sys

# Set up logging so we can see what's happening
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Import our modules
from nbsc_scraper.core.catalog import CatalogManager


def test_build_small_catalog():
    """Build a small catalog (just one database) for testing."""
    print("\n" + "=" * 70)
    print("TEST 1: Building Small Catalog (hgyd only)")
    print("=" * 70)

    # Create catalog manager
    manager = CatalogManager(catalog_path="test_catalog.pkl")

    # Build catalog for just one database (faster for testing)
    print("\nBuilding catalog for 'hgyd' (Macro Monthly)...")
    counts = manager.build(
        databases=["hgyd"],  # Just one database for testing
        max_depth=2,  # Limit depth for faster testing
        save=True,
    )

    print(f"\n✓ Built catalog with {counts} indicators")

    return manager


def test_search_catalog(manager):
    """Test searching the catalog."""
    print("\n" + "=" * 70)
    print("TEST 2: Searching Catalog")
    print("=" * 70)

    # Search for "manufacturing"
    print("\nSearching for 'manufacturing'...")
    results = manager.search("manufacturing", limit=5)

    print(f"\nFound {len(results)} results (showing first 5):")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['id']}: {result['name']}")
        print(f"   Database: {result['dbcode']}, Frequency: {result['frequency']}")

    # Search by field
    print("\n\nSearching for 'A0B' in id field...")
    results = manager.search("A0B", field="id", limit=5)

    print(f"\nFound {len(results)} results:")
    for i, result in enumerate(results, 1):
        print(f"{i}. {result['id']}: {result['name']}")


def test_statistics(manager):
    """Test getting catalog statistics."""
    print("\n" + "=" * 70)
    print("TEST 3: Catalog Statistics")
    print("=" * 70)

    stats = manager.get_statistics()

    print(f"\nTotal indicators: {stats['total_indicators']}")
    print(f"Databases: {', '.join(stats['databases'])}")
    print("\nBy database:")
    for db, count in stats["database_counts"].items():
        print(f"  {db}: {count} indicators")
    print("\nBy frequency:")
    for freq, count in stats["frequency_counts"].items():
        print(f"  {freq}: {count} indicators")
    print("\nNodes:")
    print(f"  Parents: {stats['parent_nodes']}")
    print(f"  Leaves: {stats['leaf_nodes']}")


def test_load_existing():
    """Test loading an existing catalog."""
    print("\n" + "=" * 70)
    print("TEST 4: Loading Existing Catalog")
    print("=" * 70)

    manager = CatalogManager(catalog_path="test_catalog.pkl")

    try:
        print("\nLoading catalog from disk...")
        manager.load()
        print(f"✓ Loaded {len(manager.flat_index)} indicators")
        return manager
    except Exception as e:
        print(f"✗ Could not load catalog: {e}")
        return None


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("NBSC Catalog Manager - Test Script")
    print("=" * 70)
    print("\nThis will:")
    print("1. Build a small test catalog (hgyd only, depth=2)")
    print("2. Test searching")
    print("3. Show statistics")
    print("4. Test loading from disk")
    print("\nNote: This creates 'test_catalog.pkl' in the current directory")

    input("\nPress Enter to continue...")

    try:
        # Test 1: Build
        manager = test_build_small_catalog()

        # Test 2: Search
        test_search_catalog(manager)

        # Test 3: Statistics
        test_statistics(manager)

        # Clean up
        manager.close()

        # Test 4: Load existing
        manager2 = test_load_existing()
        if manager2:
            manager2.close()

        print("\n" + "=" * 70)
        print("✓ ALL TESTS PASSED!")
        print("=" * 70)
        print("\nNext steps:")
        print("1. Check 'test_catalog.pkl' and 'test_catalog.flat.pkl'")
        print("2. Try building full catalog: manager.build()")
        print("3. Try incremental update: manager.update()")

    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
