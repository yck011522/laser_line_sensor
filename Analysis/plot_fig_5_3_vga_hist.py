# plot_fig_5_3_vga_hist.py
# -----------------------------------------------------------
# Residual distribution plot for VGA resolution (3-point subpixel)
# Dataset: T3 (validation only)
# Now uses percentile-based symmetric intervals (90% + 95%)
# -----------------------------------------------------------

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# -----------------------------------------------------------
# PATHS
# -----------------------------------------------------------

project_root = Path.cwd()
data_dir = project_root / "Data" / "2025-11-01"
analysis_dir = project_root / "Analysis"
analysis_dir.mkdir(exist_ok=True)

path_T3 = data_dir / "dataset_T3.csv"
path_calib = analysis_dir / "calibration_3pt.csv"   # created by calibration script

# -----------------------------------------------------------
# LOAD DATA
# -----------------------------------------------------------

df_T3 = pd.read_csv(path_T3)
calib = pd.read_csv(path_calib)

# -----------------------------------------------------------
# EXTRACT VGA CALIBRATION (Height = 480)
# -----------------------------------------------------------

row_vga = calib[calib["Height"] == 480].iloc[0]

slope_px_per_um = row_vga["Slope_px_per_um"]

# -----------------------------------------------------------
# FILTER T3 TO VGA
# -----------------------------------------------------------

df_vga = df_T3[df_T3["height"] == 480].copy()
df_vga = df_vga.sort_values(by="micrometer_position_um")

x_um = df_vga["micrometer_position_um"].values
y_px = df_vga["y_sub_3pt"].values

# -----------------------------------------------------------
# COMPUTE RESIDUALS (µm)
# -----------------------------------------------------------

# Predicted expected position (no intercept needed)
y_fit_px = slope_px_per_um * x_um

# Convert to µm residual
residual_um = (y_px - y_fit_px) / slope_px_per_um

# Median-centered distribution
median = np.median(residual_um)

# Percentile-based interval bounds
p5, p95 = np.percentile(residual_um, [5, 95])
p25, p975 = np.percentile(residual_um, [2.5, 97.5])

# Convert to symmetric half-widths
half90 = max(abs(p95 - median), abs(median - p5))
half95 = max(abs(p975 - median), abs(median - p25))

# -----------------------------------------------------------
# PLOTTING
# -----------------------------------------------------------

fig, ax = plt.subplots(figsize=(14, 5))

# Histogram
ax.hist(
    residual_um,
    bins=60,
    color="#4a78a5",
    alpha=0.75,
    edgecolor="black",
    linewidth=0.4
)

# Median line
ax.axvline(
    median,
    color="red",
    linestyle="--",
    linewidth=1.5,
    label=f"Median = {median:.2f} µm"
)

# Vertical bounds for reference (optional)
ax.axvline(median - half90, color="#555", linestyle=":", linewidth=1)
ax.axvline(median + half90, color="#555", linestyle=":", linewidth=1)

ax.axvline(median - half95, color="#888", linestyle=":", linewidth=1)
ax.axvline(median + half95, color="#888", linestyle=":", linewidth=1)

# Legend explaining bands
ax.plot([], [], color="#555", linestyle=":", label=f"90% (±{half90:.1f} µm)")
ax.plot([], [], color="#888", linestyle=":", label=f"95% (±{half95:.1f} µm)")

# -----------------------------------------------------------
# DIMENSION LINES (top annotations)
# -----------------------------------------------------------

y_max = ax.get_ylim()[1]

# 90% band
ax.annotate(
    f"90% (±{half90:.1f} µm)",
    xy=(median, y_max * 1.03),
    ha="center",
    fontsize=11
)
ax.hlines(y=y_max * 1.02, xmin=median - half90, xmax=median + half90, color="black")
ax.annotate("", xy=(median - half90, y_max * 1.02),
            xytext=(median + half90, y_max * 1.02),
            arrowprops=dict(arrowstyle="<->", lw=1))

# 95% band
ax.annotate(
    f"95% (±{half95:.1f} µm)",
    xy=(median, y_max * 1.12),
    ha="center",
    fontsize=11
)
ax.hlines(y=y_max * 1.11, xmin=median - half95, xmax=median + half95, color="black")
ax.annotate("", xy=(median - half95, y_max * 1.11),
            xytext=(median + half95, y_max * 1.11),
            arrowprops=dict(arrowstyle="<->", lw=1))

# -----------------------------------------------------------
# FINAL FORMATTING
# -----------------------------------------------------------

ax.set_title("Residual distribution for VGA (3-point subpixel, dataset T3)")
ax.set_xlabel("Residual error (µm)")
ax.set_ylabel("Frequency")
ax.grid(True, linestyle=":", alpha=0.3)

ax.legend(loc="upper left")

fig.tight_layout()

# -----------------------------------------------------------
# SAVE
# -----------------------------------------------------------

out_path = analysis_dir / "fig_5_3_vga_residual_hist.png"
fig.savefig(out_path, dpi=300)
print("Saved:", out_path)
