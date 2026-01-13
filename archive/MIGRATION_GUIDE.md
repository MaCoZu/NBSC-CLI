# Migration Guide: Old Scripts → New Package Structure

## 📋 Summary

The NBSC Scraper has been refactored into a proper Python package with a clean architecture. This guide explains what changed, what's obsolete, and how to use the new structure.

---

## 🗂️ File Status

### ✅ **NEW FILES** (Use these)

| File | Purpose | Usage |
|------|---------|-------|
| `nbsc_scraper/` | Main package directory | Import modules from here |
| `nbsc_scraper/core/api.py` | API client | Handles all HTTP requests |
| `nbsc_scraper/core/catalog.py` | Catalog manager | Build, search, manage catalog |
| `nbsc_scraper/utils/constants.py` | Constants | DB codes, frequencies, etc. |
| `nbsc_scraper/cli/main.py` | New CLI interface | Modern CLI with subcommands |
| `build_catalog.py` | Catalog builder script | Uses new package |

### ⚠️ **OBSOLETE FILES** (Can be archived)

| Old File | Replaced By | Action |
|----------|-------------|--------|
| `catalog_builder.py` | `build_catalog.py` + `nbsc_scraper/core/catalog.py` | Archive |
| `cli.py` | `nbsc_scraper/cli/main.py` | Keep for now (compatibility) |
| `get_indicies.py` | `nbsc_scraper/core/catalog.py` | Archive |
| `nbsc_catalog.py` | `nbsc_scraper/core/catalog.py` | Archive |

### 📦 **KEEP** (Still relevant)

| File | Purpose |
|------|---------|
| `cli.py` | Old CLI (works, keep for backward compatibility) |
| `requirements.txt` | Dependencies |
| `README.md` | Documentation |
| `.python-version` | Python version |
| `.gitignore` | Git configuration |

---

## 🏗️ New Package Structure

```
nbsc-scraper/
├── nbsc_scraper/              # 📦 Main package
│   ├── __init__.py           # Package initialization
│   ├── core/                 # Core functionality
│   │   ├── __init__.py
│   │   ├── api.py           # NBSCAPIClient class
│   │   └── catalog.py       # CatalogManager class
│   ├── cli/                  # CLI interface
│   │   ├── __init__.py
│   │   └── main.py          # CLI commands
│   └── utils/                # Utilities
│       ├── __init__.py
│       └── constants.py     # DB_METADATA, FREQUENCY_LABELS
│
├── build_catalog.py          # 🔨 Build catalog script
├── cli.py                    # 🔧 Old CLI (for compatibility)
│
├── tests/                    # 🧪 Test suite
│   ├── test_catalog_builder.py
│   └── test_catalog.py
│
└── data files/               # 📊 Data
    ├── all_indices.pkl       # Catalog file
    └── all_indices.flat.pkl  # Cached index
```

---

## 🚀 How to Use the New Structure

### 1. **Building the Catalog**

**Old way (catalog_builder.py):**
```bash
python catalog_builder.py --full
python catalog_builder.py --databases hgyd hgjd
```

**New way (build_catalog.py):**
```bash
# Incremental update (recommended)
python build_catalog.py

# Full rebuild
python build_catalog.py --full

# Build specific databases
python build_catalog.py --databases hgyd hgjd

# Custom output path
python build_catalog.py --output my_catalog.pkl
```

### 2. **Using the CLI**

**Old way (cli.py):**
```bash
python cli.py
# Interactive search and download
```

**New way (nbsc_scraper.cli.main):**
```bash
# Interactive mode (default)
python -m nbsc_scraper.cli.main
python -m nbsc_scraper.cli.main interactive

# Search command
python -m nbsc_scraper.cli.main search "manufacturing"
python -m nbsc_scraper.cli.main search "name:pmi" --limit 10

# Info command
python -m nbsc_scraper.cli.main info

# Custom catalog file
python -m nbsc_scraper.cli.main --catalog my_catalog.pkl info
```

**Both CLIs work!** You can use either:
- `cli.py` - Simple, familiar interface
- `nbsc_scraper.cli.main` - Modern, with subcommands

### 3. **Using as a Python Library**

**New way (import from package):**
```python
# Import classes
from nbsc_scraper import CatalogManager, NBSCAPIClient
from nbsc_scraper.utils.constants import DB_METADATA, FREQUENCY_LABELS

# Build catalog
manager = CatalogManager(catalog_path="all_indices.pkl")
counts = manager.build(databases=["hgyd"])
print(f"Built {sum(counts.values())} indicators")

# Search catalog
manager.load()
results = manager.search("manufacturing")
for result in results[:5]:
    print(f"{result['id']}: {result['name']}")

# Get statistics
stats = manager.get_statistics()
print(f"Total indicators: {stats['total_indicators']}")

# Use API client
api_client = NBSCAPIClient()
data = api_client.query_data(
    dbcode="hgyd",
    indicator_id="A0B01",
    time_period="LAST12"
)
api_client.close()

# Access constants
print(DB_METADATA["hgyd"])  # {'frequency': 'M', 'description': 'Macro Monthly', ...}
print(FREQUENCY_LABELS["M"])  # 'Monthly'
```

---

## 🎯 Quick Start Guide

### First Time Setup

1. **Build the catalog** (only needed once):
   ```bash
   # Quick test with one database (~30 seconds)
   python build_catalog.py --databases hgyd
   
   # Full catalog (~10 minutes)
   python build_catalog.py --full
   ```

2. **Test the CLI**:
   ```bash
   # Use new CLI
   python -m nbsc_scraper.cli.main info
   python -m nbsc_scraper.cli.main search "price"
   
   # Or use old CLI (still works)
   python cli.py
   ```

### Daily Usage

```bash
# Update catalog (incremental)
python build_catalog.py

# Search and download
python -m nbsc_scraper.cli.main interactive
# or
python cli.py
```

---

## 📊 What's Better in the New Structure?

### Old Structure Problems
- ❌ Code scattered across multiple files
- ❌ Duplicate code (catalog loading, API calls)
- ❌ Hard to import and reuse
- ❌ No proper package structure
- ❌ Constants defined in multiple places

### New Structure Benefits
- ✅ Clean separation of concerns (API, Catalog, CLI, Utils)
- ✅ Proper Python package (can be imported)
- ✅ Centralized constants
- ✅ DRY principle (Don't Repeat Yourself)
- ✅ Easy to test
- ✅ Easy to extend
- ✅ Follows Python best practices

---

## 🔄 Migration Checklist

If you're actively using the old scripts, here's how to migrate:

- [ ] **Test the new catalog builder**
  ```bash
  python build_catalog.py --databases hgyd
  ```

- [ ] **Test the new CLI**
  ```bash
  python -m nbsc_scraper.cli.main info
  python -m nbsc_scraper.cli.main search "test"
  ```

- [ ] **Update your scripts** to import from the package:
  ```python
  # Old: from catalog_builder import collect_indicators
  # New:
  from nbsc_scraper.core.catalog import CatalogManager
  manager = CatalogManager()
  ```

- [ ] **Archive old files** (optional):
  ```bash
  mkdir archive
  mv catalog_builder.py archive/
  mv get_indicies.py archive/
  mv nbsc_catalog.py archive/
  ```

- [ ] **Keep cli.py** for now (it's a good backup)

---

## 🐛 Troubleshooting

### "Catalog not found"
```bash
# Build it first
python build_catalog.py --databases hgyd
```

### "Module not found: nbsc_scraper"
```bash
# Make sure you're in the project directory
cd /home/mz/code/Scraper
python -m nbsc_scraper.cli.main info
```

### "Import error"
```bash
# Check Python path
python -c "import sys; print('\n'.join(sys.path))"

# The project directory should be in the path
```

---

## 📚 Next Steps

### For Continued Development

1. **Add more tests**
   ```bash
   pytest tests/
   ```

2. **Create pyproject.toml** for proper packaging
   - Then you can install with: `pip install -e .`
   - And use: `nbsc search "manufacturing"`

3. **Add more CLI commands**
   - `download` - Batch download indicators
   - `export` - Export to different formats
   - `stats` - Detailed statistics

4. **Documentation**
   - User guide
   - API reference
   - Examples

5. **CI/CD**
   - Automated testing
   - Code quality checks

---

## 💡 Tips

1. **Both CLIs work** - Use whichever you prefer:
   - `cli.py` - Simple, works as before
   - `nbsc_scraper.cli.main` - Modern, more features

2. **Incremental updates** - Much faster than full rebuilds:
   ```bash
   python build_catalog.py  # Updates only, ~1 minute
   ```

3. **Import anywhere**:
   ```python
   from nbsc_scraper import CatalogManager
   from nbsc_scraper.utils.constants import DB_METADATA
   ```

4. **Check catalog stats** before and after:
   ```bash
   python -m nbsc_scraper.cli.main info
   ```

---

## 📞 Questions?

- Check `REFACTORING_PLAN.md` for the full architecture plan
- Look at `nbsc_scraper/core/catalog.py` - it has extensive documentation
- Test with: `python -m nbsc_scraper.cli.main --help`

---

**Status**: ✅ Package structure complete and tested  
**Backward Compatibility**: ✅ Old `cli.py` still works  
**Ready for**: Daily use, further development, packaging
