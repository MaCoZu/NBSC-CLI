#!/usr/bin/env python
"""
Build NBSC Catalog

This script builds the catalog of NBSC indicators using the new package structure.
Usage:
    python build_catalog.py                    # Incremental update
    python build_catalog.py --full             # Full rebuild
    python build_catalog.py --databases hgyd   # Build specific databases
"""

import argparse
import sys

from nbsc_scraper.core.catalog import CatalogManager
from nbsc_scraper.utils.constants import DB_METADATA


def main():
    parser = argparse.ArgumentParser(
        description="Build NBSC indicator catalog",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Full rebuild (default is incremental update)",
    )
    parser.add_argument(
        "--databases",
        nargs="+",
        help="Specific databases to build/update (e.g., hgyd hgjd)",
        choices=list(DB_METADATA.keys()),
    )
    parser.add_argument(
        "--output",
        default="all_indices.pkl",
        help="Output catalog file path (default: all_indices.pkl)",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=10,
        help="Maximum recursion depth for tree traversal (default: 10)",
    )

    args = parser.parse_args()

    print("🔄 BUILDING NBSC CATALOG\n")

    # Create catalog manager
    manager = CatalogManager(catalog_path=args.output)

    try:
        if args.full:
            # Full build
            print("Mode: Full rebuild\n")
            counts = manager.build(
                databases=args.databases,
                max_depth=args.max_depth,
                save=True,
            )
        else:
            # Incremental update
            print("Mode: Incremental update\n")
            counts = manager.update(
                databases=args.databases,
                max_depth=args.max_depth,
            )

        # Print summary
        print("\n" + "=" * 70)
        print("✅ CATALOG BUILD COMPLETE")
        print("=" * 70)
        print(f"\nTotal indicators: {sum(counts.values())}")
        print("\nPer database:")
        for dbcode, count in counts.items():
            meta = DB_METADATA.get(dbcode, {})
            desc = meta.get("description", "Unknown")
            freq = meta.get("frequency", "?")
            print(f"  {dbcode:6} ({freq}) | {count:5} indicators | {desc}")

        print(f"\n✓ Saved to: {args.output}")
        print("\nNext steps:")
        print("  1. Interactive mode: nbsc")
        print("  2. Search: nbsc search 'manufacturing'")
        print("  3. View info: nbsc info")

    except KeyboardInterrupt:
        print("\n\n⚠️  Build interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Error building catalog: {e}")
        import traceback

        traceback.print_exc()
        return 1
    finally:
        manager.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
