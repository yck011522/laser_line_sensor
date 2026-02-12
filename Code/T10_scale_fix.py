# fix_T10_micrometer_values.py
import pandas as pd
from pathlib import Path

# --------------------------------------------------------------
# PATH SETUP
# --------------------------------------------------------------
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
path_in  = data_dir / "dataset_T10.csv"
path_out = data_dir / "dataset_T10_fixed.csv"

print("Loading:", path_in)

# --------------------------------------------------------------
# LOAD DATA
# --------------------------------------------------------------
df = pd.read_csv(path_in)

if "micrometer_position_um" not in df.columns:
    raise RuntimeError("Column 'micrometer_position_um' not found in dataset_T10.csv")

# --------------------------------------------------------------
# FIX VALUES (multiply by 10)
# --------------------------------------------------------------
df["micrometer_position_um"] = df["micrometer_position_um"] * 10

print("Corrected micrometer_position_um by ×10.")

# --------------------------------------------------------------
# SAVE TO NEW FILE
# --------------------------------------------------------------
df.to_csv(path_out, index=False)
print("Saved corrected file to:", path_out)
