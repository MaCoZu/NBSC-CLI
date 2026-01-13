# NBSC Scraper

A CLI tool for downloading economic data from the National Bureau of Statistics of China (NBSC).

## Installation

```bash
# Install in development mode
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Quick Start

### 1. Build the Catalog (Required First)

```bash
python build_catalog.py
```

This downloads the full index of available indicators (~10-15 minutes). Options:
- `--full` - Full rebuild (default is incremental)
- `--databases hgyd hgjd` - Build specific databases only
- `--output catalog.pkl` - Custom output path

### 2. Search & Download Data

**Interactive Mode (Recommended)**
```bash
nbsc interactive
# or just: nbsc
```

**Search Only**
```bash
nbsc search "manufacturing"
nbsc search "name:pmi"
nbsc search "id:A0B" -l 50
```

**Catalog Info**
```bash
nbsc info
```

## Usage Examples

### Interactive Mode Workflow
```bash
$ python -m nbsc_scraper.cli.main interactive
✓ Loaded 15847 indicators

=== NBSC Indicator Browser ===
Search tips:
  - Plain search: 'manufacturing' (searches all fields)
  - Field search: 'name:pmi' or 'id:A0B' or 'dbcode:hgyd'

Search (or 'q' to quit): pmi

Found 15 results (showing 15):

#    Name                                           Code    DB     Freq
---- ---------------------------------------------- ------- ------ ----
1    Manufacturing PMI                              A0B0101 hgyd   M
2    Non-Manufacturing PMI                          A0B0201 hgyd   M
...

Select # (Enter to search again): 1

✓ Manufacturing PMI
  Code: A0B0101
  Database: hgyd
  Frequency: Monthly (M)

1. Last 12 periods  2. Last 36 periods  3. Last 60 periods  4. All
Date range [2]: 3

Download? (y/n): y

✓ Saved 60 data points to A0B0101_m_last60.csv
```

### Search Syntax

- **Plain search**: `gdp` - searches all fields
- **Field search**: 
  - `name:gdp` - search by indicator name
  - `id:A010101` - search by indicator ID
  - `dbcode:hgyd` - search by database code

## Output Format

Data is saved as CSV with two columns:
```csv
date,value
202301,50.1
202302,52.6
202303,51.9
...
```

Date format varies by frequency:
- **Annual**: `2023`
- **Quarterly**: `2023A` (Q1), `2023B` (Q2), `2023C` (Q3), `2023D` (Q4)
- **Monthly**: `202301`, `202302`, etc.

## Available Databases

| Code | Frequency | Description |
|------|-----------|-------------|
| hgyd | Monthly | National Monthly Data |
| hgjd | Quarterly | National Quarterly Data |
| hgnd | Annual | National Annual Data |
| fsyd | Monthly | Provincial Monthly Data |
| fsjd | Quarterly | Provincial Quarterly Data |
| fsnd | Annual | Provincial Annual Data |

## Project Structure

```
nbsc_scraper/
├── core/           # Core functionality
│   ├── api.py      # API client
│   ├── catalog.py  # Catalog management
├── cli/            # CLI interface
│   └── main.py     # CLI commands
├── utils/          # Utilities
│   └── constants.py # Database metadata
```

## Troubleshooting

**Catalog not found error?**
```bash
python build_catalog.py --full
```

**Need to rebuild specific databases?**
```bash
python build_catalog.py --databases hgyd hgjd --full
```

**Want to see catalog stats?**
```bash
python -m nbsc_scraper.cli.main info
```

## Requirements

- Python 3.8+
- requests >= 2.31.0
- **Network access to https://data.stats.gov.cn** (may require VPN if accessing from outside China)

⚠️ **Important:** The NBSC API may be geoblocked or require VPN access from certain locations. If you get connection errors, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## License

MIT License - See LICENSE file for details

## Notes

- The NBSC API has rate limits; the catalog builder includes delays
- Catalog file (`all_indices.pkl`) is ~15MB and cached locally
- CSV files and catalog files are gitignored by default
