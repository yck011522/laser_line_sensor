import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Import canonical resolution order + legend labels
from resolution_manifest import RESOLUTION_INFO, RESOLUTIONS_ORDERED, legend_label

# =========================================================
# PATHS / CONFIG
# =========================================================

# Run from project root: .../2025-10 Laser Line Sensor/
data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(parents=True, exist_ok=True)

path_T4 = data_dir / "dataset_T4.csv"
print("Using T4 dataset:", path_T4)

# =========================================================
# CORE CALIBRATION FUNCTION
# =========================================================

def calibrate_method_T4(
    df_T4: pd.DataFrame,
    ycol: str,
    method_name: str,
    fig_filename: str,
    csv_filename: str,
):
    """
    Perform per-resolution calibration for T4 using a specified y-column.

    - Fits line y(px) = slope_px_per_um * x(µm) + intercept_px
    - Converts residuals from px -> µm via 1/slope
    - Computes full-scale and RMS linearity in µm
    - Produces vertical 2x1 plot (calibration + residual in µm)
    - Saves figure PNG and calibration CSV.

    Parameters
    ----------
    df_T4 : DataFrame
        Raw T4 dataset.
    ycol : str
        One of ['y_int', 'y_sub_3pt', 'y_sub_5pt'].
    method_name : str
        Short label for titles, e.g. 'Integer', '3-point', '5-point'.
    fig_filename : str
        Output PNG filename (relative to Analysis).
    csv_filename : str
        Output CSV filename (relative to Analysis).
    """

    # --- Compute mean per (resolution, width, height, micrometer_position_um) ---
    g = (
        df_T4
        .groupby(["resolution", "width", "height", "micrometer_position_um"])[ycol]
        .mean()
        .reset_index()
    )

    # Determine which resolutions are present in this dataset, in canonical order
    res_available = [r for r in RESOLUTIONS_ORDERED if r in g["resolution"].unique()]
    if not res_available:
        raise RuntimeError("No known resolutions from manifest found in T4.")

    # Build a consistent color map
    cmap = plt.get_cmap("tab10")
    color_map = {res: cmap(i % 10) for i, res in enumerate(res_available)}

    # Figure with vertical alignment, shared x-axis
    fig, (ax_calib, ax_resid) = plt.subplots(
        2, 1,
        figsize=(13, 6),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    calib_rows = []

    # --- Loop over each resolution ---
    for res in res_available:
        df_res = g[g["resolution"] == res].copy()
        if df_res.empty:
            continue

        color = color_map[res]

        x_um = df_res["micrometer_position_um"].values  # in µm
        y_px = df_res[ycol].values                     # in px

        # Linear regression: y(px) = slope_px_per_um * x(µm) + intercept_px
        slope_px_per_um, intercept_px = np.polyfit(x_um, y_px, 1)
        y_fit_px = slope_px_per_um * x_um + intercept_px

        # Residuals in px
        residual_px = y_px - y_fit_px

        # Convert residuals to µm (physical error)
        # res_um = res_px / (px/µm) = µm
        if slope_px_per_um == 0:
            # Degenerate case (should not happen), avoid division by zero
            residual_um = np.full_like(residual_px, np.nan, dtype=float)
            inv_slope_um_per_px = np.nan
        else:
            residual_um = residual_px / slope_px_per_um
            inv_slope_um_per_px = 1.0 / slope_px_per_um

        # Full-scale in µm (span of the micrometer travel)
        x_min, x_max = x_um.min(), x_um.max()
        full_scale_um = x_max - x_min

        if full_scale_um <= 0:
            full_scale_um = np.nan

        max_resid_um = float(np.nanmax(np.abs(residual_um)))
        rms_resid_um = float(np.sqrt(np.nanmean(residual_um ** 2)))

        fs_linearity_pct = (
            max_resid_um / full_scale_um * 100.0 if np.isfinite(full_scale_um) else np.nan
        )
        rms_linearity_pct = (
            rms_resid_um / full_scale_um * 100.0 if np.isfinite(full_scale_um) else np.nan
        )

        width = int(df_res["width"].iloc[0])
        height = int(df_res["height"].iloc[0])

        calib_rows.append({
            "Resolution": res,
            "Width": width,
            "Height": height,
            "CalibrationMethod": ycol,
            "Slope_px_per_um": slope_px_per_um,
            "InvSlope_um_per_px": inv_slope_um_per_px,
            "Intercept_px": intercept_px,          # <-- NEW FIELD ADDED
            "FullScale_um": full_scale_um,
            "MaxResidual_um": max_resid_um,
            "FullScaleLinearity_%": fs_linearity_pct,
            "RMSResidual_um": rms_resid_um,
            "RMSLinearity_%": rms_linearity_pct,
        })

        # -----------------------------
        # Plot calibration curve (top)
        # -----------------------------
        # Sort by x for cleaner line
        sort_idx = np.argsort(x_um)
        x_sorted = x_um[sort_idx]
        y_sorted = y_px[sort_idx]

        # Mean data points
        ax_calib.plot(
            x_sorted,
            y_sorted,
            marker="o",
            linestyle="-",
            linewidth=1.0,
            markersize=4,
            color=color,
            label=legend_label(res),
        )

        # Regression line
        x_fit = np.linspace(x_sorted.min(), x_sorted.max(), 100)
        y_fit_line = slope_px_per_um * x_fit + intercept_px
        ax_calib.plot(
            x_fit,
            y_fit_line,
            linestyle="--",
            linewidth=1.0,
            color=color,
            alpha=0.9,
        )

        # -----------------------------
        # Plot residuals in µm (bottom)
        # -----------------------------
        residual_um_sorted = residual_um[sort_idx]
        ax_resid.plot(
            x_sorted,
            residual_um_sorted,
            marker="o",
            linestyle="-",
            linewidth=1.0,
            markersize=4,
            color=color,
        )

    # --- Formatting top subplot ---
    ax_calib.set_ylabel("Detected line position (pixels)")
    ax_calib.set_title(f"T4 calibration using {method_name} peak position")
    ax_calib.grid(True, linestyle=":", alpha=0.3)

    # Legend with resolution + height
    ax_calib.legend(
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        borderaxespad=0.0,
        title="Resolution (height)",
    )

    # --- Formatting bottom subplot ---
    ax_resid.axhline(0.0, color="k", linewidth=1.0, linestyle="--", alpha=0.7)
    ax_resid.set_xlabel("Micrometer position (µm)")
    ax_resid.set_ylabel("Residual (µm)")
    ax_resid.grid(True, linestyle=":", alpha=0.3)

    fig.tight_layout()

    # --- Save figure ---
    fig_path = analysis_dir / fig_filename
    fig.savefig(fig_path, dpi=300, bbox_inches="tight")
    print(f"Saved figure: {fig_path}")

    # --- Save calibration CSV ---
    calib_df = pd.DataFrame(calib_rows)
    csv_path = analysis_dir / csv_filename
    calib_df.to_csv(csv_path, index=False)
    print(f"Saved calibration CSV: {csv_path}")

    return fig, calib_df


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    df_T4 = pd.read_csv(path_T4)

    # Integer (no subpixel) baseline
    fig_int, calib_int = calibrate_method_T4(
        df_T4=df_T4,
        ycol="y_int",
        method_name="integer",
        fig_filename="fig_5_1_yint.png",
        csv_filename="calibration_yint.csv",
    )

    # 3-point subpixel — this will be used as primary Figure 5.1
    fig_3pt, calib_3pt = calibrate_method_T4(
        df_T4=df_T4,
        ycol="y_sub_3pt",
        method_name="3-point",
        fig_filename="fig_5_1_3pt.png",
        csv_filename="calibration_3pt.csv",
    )

    # 5-point subpixel
    fig_5pt, calib_5pt = calibrate_method_T4(
        df_T4=df_T4,
        ycol="y_sub_5pt",
        method_name="5-point",
        fig_filename="fig_5_1_5pt.png",
        csv_filename="calibration_5pt.csv",
    )

    plt.show()
