import pandas as pd
from pathlib import Path

# =========================================================
# Paths
# =========================================================
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()

path_wrong = data_dir / "dataset_T9_wrong.csv"
path_fixed = data_dir / "dataset_T9.csv"

print("Loading:", path_wrong)

# =========================================================
# Load and fix
# =========================================================
df = pd.read_csv(path_wrong)

if "laser_distance_mm" not in df.columns:
    raise KeyError("Column 'laser_distance_mm' not found in dataset_T9_wrong.csv")

# Apply correction
df["laser_distance_mm"] = df["laser_distance_mm"] - 1000.0

# Save corrected file
df.to_csv(path_fixed, index=False)

print("Saved corrected file to:", path_fixed)

# Show quick before/after summary
print("\n===== QUICK CHECK =====")
print("Original distances (first 5):")
print(pd.read_csv(path_wrong)["laser_distance_mm"].head())

print("\nCorrected distances (first 5):")
print(df["laser_distance_mm"].head())
print("========================")
