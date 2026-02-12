import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ================================================================
# Paths
# ================================================================
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()

path_T10 = data_dir / "dataset_T10.csv"
path_calib = analysis_dir / "calibration_3pt.csv"

# ================================================================
# Load calibration (VGA, 3-point)
# ================================================================
df_cal = pd.read_csv(path_calib)

# Column names are:
# Resolution,Width,Height,CalibrationMethod,Slope_px_per_um,InvSlope_um_per_px,...
row = df_cal[
    (df_cal["Resolution"] == "VGA") & (df_cal["CalibrationMethod"] == "y_sub_3pt")
].iloc[0]

inv_slope = row["InvSlope_um_per_px"]  # multiply px → µm

# ================================================================
# Load T10 dataset (only VGA)
# ================================================================
df = pd.read_csv(path_T10)
df = df[df["resolution"] == "VGA"]

# Convert measured px → µm
df["measured_um"] = df["y_sub_3pt"] * inv_slope

# Extract micrometer positions and measured means
mic_um = df["micrometer_position_um"].unique()
mic_um = np.sort(mic_um)

mean_measured = []
residuals_all = []

for h in mic_um:
    subset = df[df["micrometer_position_um"] == h]
    vals = subset["measured_um"].values
    mean_measured.append(np.mean(vals))
    # store per-point residuals for the bottom subplot
    residuals_all.extend(vals - np.mean(vals))

mean_measured = np.array(mean_measured)

# ================================================================
# Fit linearity: measured_vs_micrometer
# ================================================================
a, b = np.polyfit(mic_um, mean_measured, 1)
trend = a * mic_um + b

RMS = np.sqrt(np.mean((mean_measured - trend) ** 2))
MAX = np.max(np.abs(mean_measured - trend))

print("===== T10 LINEARITY (VGA) =====")
print(f"Slope a (µm per µm) = {a:.6f}")
print(f"Intercept b (µm)    = {b:.2f}")
print(f"RMS residual (µm)    = {RMS:.3f}")
print(f"Max residual (µm)    = {MAX:.3f}")

# ================================================================
# PLOT
# ================================================================
fig = plt.figure(figsize=(13, 6))
gs = fig.add_gridspec(2, 1, height_ratios=[2, 1], hspace=0.25)

# -----------------------------
# TOP PLOT – measured vs micrometer
# -----------------------------
ax1 = fig.add_subplot(gs[0])

ax1.plot(mic_um, mean_measured, "o", color="red", markersize=6, label="Measured height")

ax1.plot(mic_um, trend, "--", color="black", linewidth=1.2, label="Linear fit")

ax1.set_ylabel("Measured height (µm)", fontsize=12)
ax1.grid(True, linestyle="--", alpha=0.5)
ax1.legend(loc="upper left")

# Leader annotation for slope a
text_x = mic_um[int(len(mic_um) * 0.55)]
text_y = trend[int(len(mic_um) * 0.55)]
ax1.annotate(
    f"Slope a = {a:.6f} µm/µm",
    xy=(text_x, text_y),
    xytext=(text_x + 500, text_y - 200),
    fontsize=12,
    arrowprops=dict(arrowstyle="->", color="gray"),
    color="black",
)

# -----------------------------
# BOTTOM PLOT – residual scatter
# -----------------------------
ax2 = fig.add_subplot(gs[1], sharex=ax1)

ax2.scatter(
    mic_um.repeat(df["micrometer_position_um"].value_counts().sort_index().values),
    residuals_all,
    s=12,
    color="blue",
    label="Residual",
)

ax2.axhline(0, color="black", linewidth=1, linestyle="--")
ax2.set_ylabel("Residual (µm)", fontsize=12)
ax2.set_xlabel("Micrometer position (µm)", fontsize=12)
ax2.grid(True, linestyle="--", alpha=0.5)

# Grey text box with RMS & Max residual
text = f"RMS residual = {RMS:.3f} µm\nMax residual = {MAX:.3f} µm"
ax2.text(
    0.98,
    0.02,
    text,
    fontsize=11,
    color="gray",
    ha="right",
    va="bottom",
    transform=ax2.transAxes,
)

# plt.show()

out_path = analysis_dir / "fig_5_6_long_range_linearity.png"
plt.savefig(out_path, dpi=200)
print(f"\nSaved figure to: {out_path}")
