# ================================================================
#  Figure 5.2 — RMSResidual and RMSLinearity with leader annotations
# ================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

project_dir = Path.cwd()
analysis_dir = project_dir / "Analysis"

# Input CSVs
file_yint = analysis_dir / "calibration_yint.csv"
file_3pt  = analysis_dir / "calibration_3pt.csv"
file_5pt  = analysis_dir / "calibration_5pt.csv"

# Load
df_yint = pd.read_csv(file_yint)
df_3pt  = pd.read_csv(file_3pt)
df_5pt  = pd.read_csv(file_5pt)

df_yint["Method"] = "Integer"
df_3pt["Method"]  = "3-point"
df_5pt["Method"]  = "5-point"

df_all = pd.concat([df_yint, df_3pt, df_5pt], ignore_index=True)
df_all = df_all.sort_values(by="Height")

methods = ["Integer", "3-point", "5-point"]
colors = {"Integer": "tab:red", "3-point": "tab:blue", "5-point": "tab:green"}

# ---------------------------------------------------------------
#  FIGURE — more landscape, compact vertical spacing
# ---------------------------------------------------------------
plt.close("all")
fig, (ax1, ax2) = plt.subplots(
    2, 1,
    figsize=(13, 6),      # <<< landscape-style figure
    sharex=True,
    gridspec_kw={"height_ratios": [1.0, 0.85], "hspace": 0.12}
)

# ---------------------------------------------------------------
#  TOP: RMS RESIDUAL (µm)
# ---------------------------------------------------------------
for m in methods:
    df_m = df_all[df_all["Method"] == m]
    ax1.plot(
        df_m["Height"], df_m["RMSResidual_um"],
        marker="o", markersize=5, linewidth=2,
        label=m, color=colors[m]
    )

ax1.set_ylabel("RMS residual (µm)", fontsize=12)
ax1.grid(True, alpha=0.3)
ax1.set_ylim(bottom=0)   # <<< start Y-axis at 0
ax1.legend(title="Method", loc="upper right")

# ---------------------------------------------------------------
#  Add LEADER ANNOTATIONS for 3-point and 5-point curves
# ---------------------------------------------------------------

# Choose representative points:
#   (480 px, RMS ~10 µm) for 3-point
#   (768 px, RMS ~9 µm)  for 5-point

# 3-point annotation
ax1.annotate(
    "3-point subpixel",
    xy=(480, float(df_all[(df_all["Height"]==480) & 
                          (df_all["Method"]=="3-point")]["RMSResidual_um"])),
    xytext=(600, 18),
    arrowprops=dict(arrowstyle="->", lw=1),
    fontsize=11, color="tab:blue"
)

# 5-point annotation
ax1.annotate(
    "5-point subpixel (overlaps)",
    xy=(768, float(df_all[(df_all["Height"]==768) & 
                          (df_all["Method"]=="5-point")]["RMSResidual_um"])),
    xytext=(980, 22),
    arrowprops=dict(arrowstyle="->", lw=1),
    fontsize=11, color="tab:green"
)

# ---------------------------------------------------------------
#  BOTTOM: RMS LINEARITY (%)
# ---------------------------------------------------------------
for m in methods:
    df_m = df_all[df_all["Method"] == m]
    ax2.plot(
        df_m["Height"], df_m["RMSLinearity_%"],
        marker="o", markersize=5, linewidth=2,
        color=colors[m]
    )

ax2.set_xlabel("Resolution height (pixels)", fontsize=12)
ax2.set_ylabel("RMS linearity (%)", fontsize=12)
ax2.grid(True, alpha=0.3)
ax2.set_ylim(bottom=0)   # <<< start Y-axis at 0

# ---------------------------------------------------------------
# SAVE
# ---------------------------------------------------------------
output_path = analysis_dir / "fig_5_2_comparison_rms.png"
fig.savefig(output_path, dpi=220, bbox_inches="tight")
print(f"Saved: {output_path}")
