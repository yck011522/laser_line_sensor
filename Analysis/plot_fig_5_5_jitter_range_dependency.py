import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


# =========================================================
# Paths
# =========================================================
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(exist_ok=True)

path_T7 = data_dir / "dataset_T7.csv"
path_T8 = data_dir / "dataset_T8.csv"
path_T9 = data_dir / "dataset_T9.csv"


# =========================================================
# Helper: compute jitter σ grouped by (distance, height)
# =========================================================
def compute_jitter(df):
    df_vga = df[df["resolution"] == "VGA"].copy()

    groups = df_vga.groupby(["laser_distance_mm", "micrometer_position_um"])
    jitter_list = []

    # VGA inverse slope (from calibration_3pt.csv)
    inv_slope_um_per_px = 54.14138578

    for (dist_mm, h_um), g in groups:
        jitter_px = g["y_sub_3pt"].std()
        jitter_um = jitter_px * inv_slope_um_per_px

        jitter_list.append({
            "distance_m": dist_mm / 1000.0,
            "height_um": h_um,
            "jitter_um": jitter_um,
        })

    return pd.DataFrame(jitter_list)


# =========================================================
# Load and compute jitter
# =========================================================
df_T7 = pd.read_csv(path_T7)
df_T8 = pd.read_csv(path_T8)
df_T9 = pd.read_csv(path_T9)

jit_T7 = compute_jitter(df_T7)
jit_T8 = compute_jitter(df_T8)
jit_T9 = compute_jitter(df_T9)


# =========================================================
# Helper: fit line through mean jitter per distance
# =========================================================
def fit_line(df):
    """
    Returns x_fit, y_fit, style
    - For 1–2 distance points: direct connection, 'dashed'
    - For >=3 points: linear regression, 'solid'
    """
    grouped = df.groupby("distance_m")["jitter_um"].mean().reset_index()
    x = grouped["distance_m"].values
    y = grouped["jitter_um"].values

    order = np.argsort(x)
    x_sorted = x[order]
    y_sorted = y[order]

    if len(x_sorted) <= 2:
        # Just connect the mean points
        return x_sorted, y_sorted, "dashed"

    coef = np.polyfit(x_sorted, y_sorted, 1)
    x_fit = np.linspace(x_sorted.min(), x_sorted.max(), 200)
    y_fit = coef[0] * x_fit + coef[1]
    return x_fit, y_fit, "solid"


# Compute fits
fit_T7_x, fit_T7_y, style_T7 = fit_line(jit_T7)
fit_T8_x, fit_T8_y, style_T8 = fit_line(jit_T8)
fit_T9_x, fit_T9_y, style_T9 = fit_line(jit_T9)


# =========================================================
# Plotting: two stacked subplots
# =========================================================
fig, (ax_top, ax_bot) = plt.subplots(
    2, 1, figsize=(13, 7), sharex=True, gridspec_kw={"height_ratios": [1, 1]}
)
plt.subplots_adjust(hspace=0.08)

# ---------------- TOP: T7 + T8 (raised floor) ----------------
ax_top.scatter(
    jit_T7["distance_m"], jit_T7["jitter_um"],
    c="red", alpha=0.8, s=40,
    label="T7 – Pendulum laser (raised floor)"
)
ax_top.scatter(
    jit_T8["distance_m"], jit_T8["jitter_um"],
    c="blue", alpha=0.8, s=40,
    label="T8 – Stationary emitter (raised floor)"
)

ax_top.plot(fit_T7_x, fit_T7_y, linestyle=style_T7, color="red", linewidth=2)
ax_top.plot(fit_T8_x, fit_T8_y, linestyle=style_T8, color="blue", linewidth=2)

ax_top.set_ylabel("Jitter σ (µm)", fontsize=13)
ax_top.grid(True, linestyle=":", alpha=0.5)
ax_top.legend(fontsize=11, loc="upper left")

# Give some headroom so scatter doesn’t touch top border
if not jit_T7.empty or not jit_T8.empty:
    ymax_top = max(
        jit_T7["jitter_um"].max() if not jit_T7.empty else 0,
        jit_T8["jitter_um"].max() if not jit_T8.empty else 0,
    )
    ax_top.set_ylim(0, ymax_top * 1.15)


# ---------------- BOTTOM: T9 (concrete floor) ----------------
ax_bot.scatter(
    jit_T9["distance_m"], jit_T9["jitter_um"],
    c="green", alpha=0.8, s=40,
    label="T9 – Pendulum laser (concrete floor)"
)

ax_bot.plot(fit_T9_x, fit_T9_y, linestyle=style_T9, color="green", linewidth=2)

ax_bot.set_xlabel("Emitter distance (m)", fontsize=13)
ax_bot.set_ylabel("Jitter σ (µm)", fontsize=13)
ax_bot.grid(True, linestyle=":", alpha=0.5)
ax_bot.legend(fontsize=11, loc="upper left")

if not jit_T9.empty:
    ymax_bot = jit_T9["jitter_um"].max()
    ax_bot.set_ylim(0, ymax_bot * 1.2 if ymax_bot > 0 else 5)

# No title here; caption will be in the paper
out_path = analysis_dir / "fig_5_5_jitter_range_dependency.png"
plt.savefig(out_path, dpi=300, bbox_inches="tight")
print("Saved:", out_path)

# plt.show()
