import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# ---------------------------------------------------------
# Paths (same convention as all earlier scripts)
# ---------------------------------------------------------
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(exist_ok=True)

path_T7 = data_dir / "dataset_T7.csv"
path_T8 = data_dir / "dataset_T8.csv"
path_calib = analysis_dir / "calibration_3pt.csv"

print("Loading:")
print(" T7 ->", path_T7)
print(" T8 ->", path_T8)
print(" Calibration ->", path_calib)

df_T7 = pd.read_csv(path_T7)
df_T8 = pd.read_csv(path_T8)
calib = pd.read_csv(path_calib)

# ---------------------------------------------------------
# Use ONLY VGA (640x480) with 3-point subpixel peak
# ---------------------------------------------------------
VGA_ROW = calib[calib["Resolution"] == "VGA"].iloc[0]
slope_px_per_um = VGA_ROW["Slope_px_per_um"]
inv_slope_um_per_px = VGA_ROW["InvSlope_um_per_px"]

print("\nUsing VGA calibration:")
print(" slope_px_per_um =", slope_px_per_um)
print(" inv_slope_um_per_px =", inv_slope_um_per_px)

# Filter to VGA rows only
df_T7 = df_T7[df_T7["resolution"] == "VGA"].copy()
df_T8 = df_T8[df_T8["resolution"] == "VGA"].copy()

# Emitter distances for each dataset
distances_T7 = sorted(df_T7["laser_distance_mm"].unique())
distances_T8 = sorted(df_T8["laser_distance_mm"].unique())

print("\nT7 distances:", distances_T7)
print("T8 distances:", distances_T8)

# ---------------------------------------------------------
# Utility: compute linear fit and residuals in µm
# ---------------------------------------------------------
def compute_fit(df):
    """Fit y_sub_3pt(px) = a * x_um + b, compute residuals in µm."""
    x_um = df["micrometer_position_um"].values.astype(float)
    y_px = df["y_sub_3pt"].values.astype(float)

    # Linear regression in px
    a, b = np.polyfit(x_um, y_px, 1)
    y_fit_px = a * x_um + b

    # Convert residuals to micrometers
    residual_um = (y_px - y_fit_px) / a

    RMS = np.sqrt(np.mean(residual_um**2))
    return a, b, residual_um, RMS

# ---------------------------------------------------------
# Create figure with 4 subplots
# ---------------------------------------------------------
fig, axs = plt.subplots(
    2, 2,
    figsize=(12, 10),
    sharex=False,
    sharey=False
)

subplot_defs = [
    ("T7", df_T7, distances_T7[0]),   # T7 @ 8000
    ("T7", df_T7, distances_T7[1]),   # T7 @ 13000
    ("T8", df_T8, distances_T8[0]),   # T8 @ 5000
    ("T8", df_T8, distances_T8[1]),   # T8 @ 8000
]

for ax, (label, df_all, dist) in zip(axs.ravel(), subplot_defs):
    df = df_all[df_all["laser_distance_mm"] == dist].copy()
    df = df.sort_values("micrometer_position_um")

    # Compute regression and residuals
    a, b, res_um, RMS_um = compute_fit(df)

    # Prepare plots
    x = df["micrometer_position_um"].values
    y_px = df["y_sub_3pt"].values
    y_fit = a * x + b

    # Scatter of pixel positions
    ax.plot(x, y_px,
            marker="o", markersize=4, linestyle="none",
            label="Measured (px)")

    # Fit line
    ax.plot(x, y_fit,
            linestyle="--", linewidth=1.2, color="red",
            label="Linear fit")

    # Annotate RMS
    ax.text(
        0.05, 0.95,
        f"RMS residual = {RMS_um:.1f} µm",
        transform=ax.transAxes,
        va="top", ha="left",
        fontsize=10,
        bbox=dict(facecolor="white", alpha=0.7, edgecolor="none")
    )

    # Titles
    ax.set_title(f"{label} @ {dist/1000:.1f} m")
    ax.set_xlabel("Micrometer height (µm)")
    ax.set_ylabel("Detected peak (px)")
    ax.grid(True, linestyle=":", alpha=0.4)

fig.tight_layout()
outpath = analysis_dir / "fig_5_5_long_range_VGA.png"
plt.savefig(outpath, dpi=300)
print("\nSaved figure:", outpath)

plt.show()
