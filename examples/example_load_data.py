"""Example: Load NBSC data into pandas DataFrame."""

from nbsc import load_data

# Load Manufacturing PMI data (last 12 months)
df = load_data("A0B01", last_n=12)

print("DataFrame shape:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())
print("\nFirst 5 rows:")
print(df.head())
print("\nLast 5 rows:")
print(df.tail())
print("\nData types:")
print(df.dtypes)
print("\nBasic statistics:")
print(df.describe())
