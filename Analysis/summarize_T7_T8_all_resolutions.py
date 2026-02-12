import numpy as np
import pandas as pd
from pathlib import Path

# =========================================================
# CONFIG
# =========================================================

root = Path.cwd()
data_dir = root / "Data" / "2025-11-01"
analysis_dir = root / "Analysis"
analysis_dir.mkdir(parents=True, exist_ok=True)

path_T7 = data_dir / "dataset_T7.csv"
path_T8 = data_dir / "dataset_T8.csv"

Y_COL = "y_sub_3pt"   # subpixel peak column to analyze

out_csv = analysis_dir / "long_range_summary_T7_T8_all_resolutions.csv"


# =========================================================
# HELPER: summarize one dataset (T7 or T8)
# =========================================================

def summarize_dataset(df_in: pd.DataFrame, dataset_name: str):
    """
    For a given dataset (T7 or T8), compute internal linearity and jitter
    per (emitter distance, resolution).
    Returns a list of dict rows for later concatenation.
    """
    rows = []

    # Ensure we don't mutate the original
    df = df_in.copy()

    # List of emitter distances present
    distances = sorted(df["laser_distance_mm"].unique())
    print(f"\n==================== {dataset_name} ====================")
    print("Emitter distances (mm):", distances)

    for dist in distances:
        df_d = df[df["laser_distance_mm"] == dist]

        # For each resolution at this distance
        resolutions = sorted(df_d["resolution"].unique())
        print(f"\n  --- Distance = {dist} mm ---")
        print(f"  Resolutions: {resolutions}")

        for res in resolutions:
            df_dr = df_d[df_d["resolution"] == res].copy()
            if df_dr.empty:
                continue

            width = int(df_dr["width"].iloc[0])
            height = int(df_dr["height"].iloc[0])

            # Group by micrometer height
            g = (
                df_dr
                .groupby("micrometer_position_um")[Y_COL]
                .agg(["mean", "std"])
                .reset_index()
                .rename(columns={
                    "micrometer_position_um": "h_um",
                    "mean": "y_px_mean",
                    "std": "y_px_std",
                })
            )

            # Remove NaNs (can happen if only 1 sample per group)
            g = g.dropna(subset=["y_px_mean", "y_px_std"])
            h_um = g["h_um"].values
            y_px_mean = g["y_px_mean"].values
            y_px_std = g["y_px_std"].values

            if len(h_um) < 2:
                # Not enough points for a meaningful fit
                print(f"    [SKIP] {res}: not enough height points ({len(h_um)})")
                continue

            # Linear fit: y_px = a_px_per_um * h_um + b_px
            a_px_per_um, b_px = np.polyfit(h_um, y_px_mean, 1)
            y_fit_px = a_px_per_um * h_um + b_px

            # Residuals in px
            resid_px = y_px_mean - y_fit_px

            # Guard against degenerate slope
            if a_px_per_um == 0 or not np.isfinite(a_px_per_um):
                print(f"    [WARN] {res}: degenerate slope {a_px_per_um}, skipping µm conversion.")
                continue

            # Convert to µm using local slope (µm = px / (px/µm))
            resid_um = resid_px / a_px_per_um
            std_um = y_px_std / a_px_per_um

            rms_res_um = float(np.sqrt(np.mean(resid_um**2)))
            max_res_um = float(np.max(np.abs(resid_um)))
            avg_jitter_um = float(np.mean(std_um))
            max_jitter_um = float(np.max(std_um))

            # Print compact summary for this (distance, resolution)
            print(f"    [{res:7s}] h_pts={len(h_um):2d}  "
                  f"slope={a_px_per_um:.6e} px/µm  "
                  f"RMS_res={rms_res_um:7.2f} µm  "
                  f"avg_jit={avg_jitter_um:7.2f} µm")

            row = {
                "Dataset": dataset_name,
                "EmitterDistance_mm": float(dist),
                "Resolution": res,
                "Width": width,
                "Height": height,
                "NumHeights": int(len(h_um)),
                "Slope_px_per_um": float(a_px_per_um),
                "Intercept_px": float(b_px),
                "RMSResidual_um": rms_res_um,
                "MaxResidual_um": max_res_um,
                "AvgJitter_um": avg_jitter_um,
                "MaxJitter_um": max_jitter_um,
            }
            rows.append(row)

    return rows


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    df_T7 = pd.read_csv(path_T7)
    df_T8 = pd.read_csv(path_T8)

    rows_T7 = summarize_dataset(df_T7, "T7_pendulum")
    rows_T8 = summarize_dataset(df_T8, "T8_stationary")

    all_rows = rows_T7 + rows_T8
    summary_df = pd.DataFrame(all_rows)

    # Save CSV
    summary_df.to_csv(out_csv, index=False)
    print(f"\nSaved long-range summary to: {out_csv}")

    # Quick high-level comparison for VGA only (if present)
    print("\n==================== QUICK VGA COMPARISON ====================")
    vga_mask = (summary_df["Height"] == 480)
    if vga_mask.any():
        vga_df = summary_df[vga_mask].copy()
        for dataset in sorted(vga_df["Dataset"].unique()):
            sub = vga_df[vga_df["Dataset"] == dataset]
            mean_rms = sub["RMSResidual_um"].mean()
            mean_jit = sub["AvgJitter_um"].mean()
            print(f"{dataset:12s}: mean RMS = {mean_rms:7.2f} µm, "
                  f"mean jitter = {mean_jit:7.2f} µm")
    else:
        print("No VGA (Height=480) entries found in summary.")
