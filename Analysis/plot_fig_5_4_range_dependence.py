import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

project_root = Path.cwd()
data_dir = project_root / "Data" / "2025-11-01"
analysis_dir = project_root / "Analysis"
analysis_dir.mkdir(exist_ok=True, parents=True)

path_T6 = data_dir / "dataset_T6.csv"
path_calib = analysis_dir / "calibration_3pt.csv"

HEIGHT_TARGET = 480  # VGA


# =========================================================
# LOAD DATA & CALIBRATION
# =========================================================

df = pd.read_csv(path_T6)
calib = pd.read_csv(path_calib)

# Use VGA row from calibration
row_vga = calib[calib["Height"] == HEIGHT_TARGET].iloc[0]

slope_px_per_um = row_vga["Slope_px_per_um"]
intercept_px = row_vga["Intercept_px"]      # we now use this properly

print("VGA calibration:")
print(f"  slope_px_per_um = {slope_px_per_um:.6f}")
print(f"  intercept_px    = {intercept_px:.3f}")

# Keep only VGA rows from T6
df_vga = df[df["height"] == HEIGHT_TARGET].copy()
if df_vga.empty:
    raise RuntimeError("No VGA rows (height=480) found in dataset_T6.csv")

# Convert pixel position to µm using the same law as Fig. 5.1
df_vga["y_um"] = (df_vga["y_sub_3pt"] - intercept_px) / slope_px_per_um


# =========================================================
# GROUP BY EMITTER DISTANCE: MEAN + STD IN µm
# =========================================================

g = (
    df_vga
    .groupby("laser_distance_mm")["y_um"]
    .agg(["mean", "std"])
    .reset_index()
    .rename(columns={"mean": "mean_um", "std": "std_um"})
)

distances = g["laser_distance_mm"].values
mean_height_um = g["mean_um"].values
std_height_um = g["std_um"].values

print(f"Stddev range (µm): {std_height_um.min():.2f} – {std_height_um.max():.2f}")


# =========================================================
# FIT TREND LINE (VISUALIZATION ONLY)
# =========================================================

slope_um_per_mm, intercept_um = np.polyfit(distances, mean_height_um, 1)
trend_um = slope_um_per_mm * distances + intercept_um

residuals_um = mean_height_um - trend_um

# Reasonable y-limits for residual subplot
pad = 20.0
res_min = residuals_um.min() - pad
res_max = residuals_um.max() + pad


# =========================================================
# PLOTTING
# =========================================================

fig, (ax1, ax2, ax3) = plt.subplots(
    3, 1,
    figsize=(13, 7),
    # dpi=150,                 # lower DPI -> bigger text at same pixel size
    sharex=True,
    gridspec_kw={"height_ratios": [3, 2, 2]},
)

# -------------------------------
# TOP: Mean height vs distance
# -------------------------------

ax1.plot(
    distances,
    mean_height_um,
    "o",
    color="red",
    label="Mean height",
)

# trend line (just visual)
x_fit = np.linspace(distances.min(), distances.max(), 200)
y_fit = slope_um_per_mm * x_fit + intercept_um
ax1.plot(
    x_fit,
    y_fit,
    "--",
    color="black",
    label="Trend line (visualization)",
)

ax1.set_title("Range dependence using dataset T6 (VGA, 3-point subpixel)")
ax1.set_ylabel("Measured height (µm)")
ax1.grid(True, linestyle=":", alpha=0.4)
ax1.legend(loc="upper left")

# -------------------------------
# MIDDLE: Residuals vs distance
# -------------------------------

ax2.plot(
    distances,
    residuals_um,
    "-o",
    color="blue",
    label="Residual of mean vs trend",
)

ax2.axhline(0.0, color="black", linestyle="--", alpha=0.7)
ax2.set_ylim(res_min, res_max)

ax2.set_ylabel("Residual (µm)")
ax2.grid(True, linestyle=":", alpha=0.4)
ax2.legend(loc="upper left")

# Mechanical straightness annotation
ax2.text(
    0.94,
    0.03,
    "Linear actuator straightness:\n±0.05 mm per 300 mm (CCM W40-10)",
    transform=ax2.transAxes,
    ha="right",
    va="bottom",
    fontsize=9,
    color="gray",
    alpha=0.7,
)

# -------------------------------
# BOTTOM: Stddev (jitter) vs distance
# -------------------------------

ax3.plot(
    distances,
    std_height_um,
    "-o",
    color="green",
)

ax3.set_xlabel("Emitter distance (mm)")
ax3.set_ylabel("Stddev (µm)")
ax3.grid(True, linestyle=":", alpha=0.4)

fig.tight_layout()

out_path = analysis_dir / "fig_5_4_range_dependence.png"
fig.savefig(out_path, bbox_inches="tight")
print(f"Saved figure: {out_path}")

# plt.show()
