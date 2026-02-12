# plot_T10_linearity.py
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

path_T10 = data_dir / "dataset_T10.csv"
path_calib = analysis_dir / "calibration_3pt.csv"

# ==============================================================
# LOAD CALIBRATION (VGA, 3-point peak)
# ==============================================================
calib = pd.read_csv(path_calib)
row_vga = calib[calib["Resolution"] == "VGA"].iloc[0]

slope_px_per_um = row_vga["Slope_px_per_um"]
inv_slope = row_vga["InvSlope_um_per_px"]

print("Using VGA 3-point calibration:")
print(f"  slope_px_per_um = {slope_px_per_um:.8f}")
print(f"  inv_slope_um_per_px = {inv_slope:.8f}")

# ==============================================================
# LOAD T10 DATASET
# ==============================================================
df = pd.read_csv(path_T10)

# VGA only
df = df[df["resolution"] == "VGA"].copy()

if df.empty:
    raise RuntimeError("No VGA rows found in dataset_T10.csv")

# ==============================================================
# PREPARE DATA FOR LINEAR FIT
# ==============================================================
# micrometer position (µm)
x_um = df["micrometer_position_um"].values

# observed peak (px)
y_px = df["y_sub_3pt"].values

# convert to height in µm
y_um = y_px * inv_slope

# ==============================================================
# LINEAR REGRESSION
# y_um ≈ a*x_um + b
# ==============================================================
a, b = np.polyfit(x_um, y_um, 1)
y_fit = a * x_um + b
residuals = y_um - y_fit

RMS = np.sqrt(np.mean(residuals**2))
max_res = np.max(np.abs(residuals))

print("\n===== T10 LINEARITY (VGA) =====")
print(f"Slope a (µm per µm) = {a:.6f}")
print(f"Intercept b (µm)    = {b:.2f}")
print(f"RMS residual (µm)    = {RMS:.3f}")
print(f"Max residual (µm)    = {max_res:.3f}")

# ==============================================================
# SAVE CSV SUMMARY
# ==============================================================
summary = pd.DataFrame([{
    "Slope_um_per_um": a,
    "Intercept_um": b,
    "RMS_residual_um": RMS,
    "Max_residual_um": max_res,
    "Num_height_points": len(x_um)
}])

summary_path = analysis_dir / "T10_linearity_summary.csv"
summary.to_csv(summary_path, index=False)
print(f"Saved summary to {summary_path}")

# ==============================================================
# PLOT FIGURE (CALIBRATION + RESIDUALS)
# ==============================================================
fig, (ax1, ax2) = plt.subplots(
    2, 1,
    figsize=(10, 8),
    sharex=True,
    gridspec_kw={"height_ratios": [3, 1]},
)

# --- Top plot: linear fit ---
ax1.plot(x_um, y_um, "o", color="steelblue", markersize=6, label="Measured (µm)")
ax1.plot(x_um, y_fit, "-", color="red", linewidth=2, label="Linear fit")

ax1.set_ylabel("Detected height (µm)")
ax1.set_title("T10: Linearity Test (VGA, 3-point subpixel)")
ax1.grid(True, linestyle="--", alpha=0.3)
ax1.legend(loc="upper left")

# --- Bottom plot: residuals ---
ax2.axhline(0, color="black", linewidth=1)
ax2.plot(x_um, residuals, "o-", color="darkgreen", markersize=5)

ax2.set_xlabel("Micrometer position (µm)")
ax2.set_ylabel("Residual (µm)")
ax2.grid(True, linestyle="--", alpha=0.3)

fig.tight_layout()

out_path = analysis_dir / "fig_T10_linearity.png"
fig.savefig(out_path, dpi=300)
plt.close()

print(f"Saved figure: {out_path}")
