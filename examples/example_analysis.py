"""Example: Comprehensive data analysis workflow with NBSC data."""

from nbsc import load_data, Catalog

# ============================================================================
# Workflow 1: Explore catalog, then load data
# ============================================================================
print("=" * 80)
print("Workflow 1: Search catalog, then load data")
print("=" * 80)

# Search for manufacturing indicators
catalog = Catalog()
catalog.load()
results = catalog.search("manufacturing", limit=10)

print(f"\nFound {len(results)} indicators:")
for r in results:
    if not r.get("is_parent"):
        print(f"  {r['code']}: {r['name'][:60]} ({r['frequency_label']})")

# Load the PMI data
print("\nLoading Manufacturing PMI data...")
df_pmi = load_data("A0B01", last_n=24)
print(f"Loaded {df_pmi.shape[0]} months of data with {df_pmi.shape[1]} indicators")

# ============================================================================
# Workflow 2: Basic data exploration
# ============================================================================
print("\n" + "=" * 80)
print("Workflow 2: Explore the data")
print("=" * 80)

# Show date range
print(f"\nDate range: {df_pmi.index.min().date()} to {df_pmi.index.max().date()}")

# Show main indicator trend
main_indicator = "Manufacturing Purchasing Managers' Index (%)"
print(f"\n{main_indicator}:")
print(f"  Current: {df_pmi[main_indicator].iloc[-1]:.1f}")
print(f"  Average: {df_pmi[main_indicator].mean():.1f}")
print(f"  Min: {df_pmi[main_indicator].min():.1f}")
print(f"  Max: {df_pmi[main_indicator].max():.1f}")

# Show recent trend
print(f"\nLast 6 months:")
print(df_pmi[main_indicator].tail(6))

# ============================================================================
# Workflow 3: Subset and analyze specific columns
# ============================================================================
print("\n" + "=" * 80)
print("Workflow 3: Work with specific indicators")
print("=" * 80)

# Select key sub-indices
key_indices = [
    "Manufacturing Purchasing Managers' Index (%)",
    "Production index (%)",
    "New orders index (%)",
]

df_key = df_pmi[key_indices]
print("\nKey PMI sub-indices:")
print(df_key.tail())

# Calculate correlations
print("\nCorrelation matrix:")
print(df_key.corr().round(2))

# ============================================================================
# Workflow 4: Time-based operations
# ============================================================================
print("\n" + "=" * 80)
print("Workflow 4: Time-based analysis")
print("=" * 80)

# Recent 3-month average
recent_avg = df_pmi[main_indicator].tail(3).mean()
print(f"\n3-month average: {recent_avg:.2f}")

# Month-over-month change
mom_change = df_pmi[main_indicator].diff()
print(f"\nMonth-over-month changes (last 6):")
print(mom_change.tail(6).round(2))

# Count expansionary periods (PMI > 50)
expansionary = (df_pmi[main_indicator] > 50).sum()
print(f"\nExpansionary periods (PMI > 50): {expansionary}/{len(df_pmi)}")

print("\n" + "=" * 80)
print("Analysis complete!")
print("=" * 80)
