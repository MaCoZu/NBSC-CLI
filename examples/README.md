# Examples

This directory contains example scripts demonstrating how to use NBSC in Python.

## Files

### `example_load_data.py`

Basic example showing how to load NBSC data into a pandas DataFrame.

**What it does:**
- Loads Manufacturing PMI data
- Shows DataFrame structure and columns
- Displays basic statistics

**Run it:**
```bash
python examples/example_load_data.py
```

### `example_analysis.py`

Comprehensive workflow demonstrating data analysis with NBSC.

**What it does:**
- Searches catalog for indicators
- Loads time-series data
- Performs basic exploratory analysis
- Calculates trends and correlations
- Shows time-based operations

**Run it:**
```bash
python examples/example_analysis.py
```

## Prerequisites

Make sure you have:
1. Installed NBSC: `pip install -e .`
2. Built the catalog: `nbsc build`

## More Information

See the main README.md for full documentation.
