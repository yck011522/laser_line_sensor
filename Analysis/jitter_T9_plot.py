# plot_T9_jitter_vs_distance.py
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ==============================================================
# PATH SETUP
# ==============================================================
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(exist_ok=True)

path_T9 = data_dir / "dataset_T9.csv"
path_calib = analysis_dir / "calibration_3pt.csv"

# ==============================================================
# LOAD CALIBRATION (VGA, 3-point peak)
# ==============================================================
calib = pd.read_csv(path_calib)

# Use VGA entry
row_vga = calib[calib["Resolution"] == "VGA"].iloc[0]
inv_slope = row_vga["InvSlope_um_per_px"]

print(f"Using VGA calibration:")
print(f"  InvSlope = {inv_slope:.6f} µm/px")

# ==============================================================
# LOAD T9 DATASET
# ==============================================================
df = pd.read_csv(path_T9)

# Filter only VGA rows
df = df[df["resolution"] == "VGA"]

# ==============================================================
# COMPUTE JITTER PER DISTANCE
# ==============================================================
distances = sorted(df["laser_distance_mm"].unique())
results = []

for d in distances:
    df_d = df[df["laser_distance_mm"] == d]

    # Subpixel peak → height in µm
    h_um = df_d["y_sub_3pt"] * inv_slope

    mean_h = h_um.mean()
    jitter = h_um.std(ddof=1)    # sample standard deviation

    results.append({
        "distance_mm": d,
        "mean_height_um": mean_h,
        "jitter_um": jitter,
        "num_samples": len(df_d)
    })

results_df = pd.DataFrame(results)

print("\n===== JITTER SUMMARY (T9) =====")
print(results_df.to_string(index=False))

# ==============================================================
# PLOT JITTER VS DISTANCE
# ==============================================================
plt.figure(figsize=(10, 6))

plt.plot(
    results_df["distance_mm"],
    results_df["jitter_um"],
    marker="o",
    markersize=8,
    linewidth=2,
    color="navy"
)

plt.title("T9: Jitter vs Emitter Distance (VGA, 3-point subpixel)")
plt.xlabel("Emitter distance (mm)")
plt.ylabel("Jitter σ (µm)")
plt.grid(True, which="both", linestyle="--", alpha=0.4)

plt.tight_layout()
out_path = analysis_dir / "fig_T9_jitter_vs_distance.png"
plt.savefig(out_path, dpi=300)
plt.close()

print(f"\nSaved plot to: {out_path}")
