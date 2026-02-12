import pandas as pd
import numpy as np
from pathlib import Path

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

# You always run from:  .../2025-10 Laser Line Sensor/
base_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()

# Write summary into the Analysis folder
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(exist_ok=True)
summary_output_path = analysis_dir / "dataset_summary.csv"

# Dataset filenames
dataset_names = [f"dataset_T{i}.csv" for i in range(1, 11)]

# Manual remarks for the paper
remarks = {
    "T1": "Discarded (unstable setup)",
    "T2": "Discarded (test disrupted)",
    "T3": "Dense Z height sweep, used for precision (5.2) & resolution analysis (5.3)",
    "T4": "Full range Z height sweep, used for calibration & linearity (5.1)",
    "T5": "Discarded (replaced by T6)",
    "T6": "Emitter distance sweep on linear track (5.4)",
    "T7": "Long-range test on raised floor, w/ pendulum laser level in office floor (5.5)",
    "T8": "Long-range test on raised floor, w/ stationary emitter (5.5)",
    "T9": "Long-range test on concrete floor, w/ pendulum laser level (5.5) for jitter analysis",
    "T10": "Long-range test on concrete floor, w/ pendulum laser level (5.6)",
}

# Manual setup description
laser_emittor = {
    "T1": "",
    "T2": "",
    "T3": "Static red laser emitter on linear track",
    "T4": "Static red laser emitter on linear track",
    "T5": "",
    "T6": "Static red laser emitter on linear track",
    "T7": "Pendulum green laser level on office floor",
    "T8": "Static green laser emitter on office floor",
    "T9": "Pendulum green laser level on concrete floor",
    "T10": "Pendulum green laser level on concrete floor",
}

# ---------------------------------------------------------
# FUNCTION TO PROCESS ONE DATASET
# ---------------------------------------------------------


def analyze_dataset(path: Path):
    df = pd.read_csv(path)

    # --- Basic counts ---
    num_rows = len(df)

    # Micrometer heights (unique values)
    heights = sorted(df["micrometer_position_um"].unique())
    num_heights = len(heights)
    if num_heights > 0:
        mic_lo = heights[0]
        mic_hi = heights[-1]
        mic_desc = f"{mic_lo} to {mic_hi} ({num_heights} steps)"
    else:
        mic_desc = "N/A"

    # Emitter distances (unique values)
    distances = sorted(df["laser_distance_mm"].unique())
    num_distances = len(distances)
    if num_distances > 0:
        dist_lo = distances[0]
        dist_hi = distances[-1]
        dist_desc = f"{dist_lo} to {dist_hi} ({num_distances} positions)"
    else:
        dist_desc = "N/A"

    # -----------------------------------------------------
    # Sampling statistics per experimental condition
    # condition = (height, distance, resolution)
    # -----------------------------------------------------
    group_cols = ["micrometer_position_um", "laser_distance_mm", "resolution"]
    cond_counts = (
        df.groupby(group_cols)
        .size()
        .reset_index(name="n_samples")
    )

    num_conditions = len(cond_counts)

    if num_conditions > 0:
        n_min = int(cond_counts["n_samples"].min())
        n_max = int(cond_counts["n_samples"].max())
        n_mean = float(cond_counts["n_samples"].mean())
    else:
        n_min = n_max = np.nan
        n_mean = np.nan

    # --- Timing ---
    # Convert ms → sec per row
    df["t_row_s"] = (df["t_snap"] + df["t_stat"] + df["t_peak"]) / 1000.0
    raw_time_s = df["t_row_s"].sum()

    # Resolution transitions → 1 second each
    res_list = df["resolution"].tolist()
    transitions = sum(
        1 for i in range(1, len(res_list)) if res_list[i] != res_list[i - 1]
    )
    res_overhead_s = transitions * 1.0

    total_time_s = raw_time_s + res_overhead_s

    # Convert to minutes
    raw_time_min = raw_time_s / 60.0
    res_overhead_min = res_overhead_s / 60.0
    total_time_min = total_time_s / 60.0

    return {
        "Rows": num_rows,
        "Micrometer Height Range": mic_desc,
        "Emitter Distance Range": dist_desc,
        "Num Conditions": num_conditions,
        "Samples/cond (min)": n_min,
        "Samples/cond (max)": n_max,
        "Samples/cond (mean)": n_mean,
        "Raw Time (min)": raw_time_min,
        "Res Overhead (min)": res_overhead_min,
        "Total Time (min)": total_time_min,
    }


# ---------------------------------------------------------
# PROCESS ALL DATASETS
# ---------------------------------------------------------

summary_rows = []

for filename in dataset_names:
    dataset_path = base_dir / filename

    if not dataset_path.exists():
        print(f"WARNING: {filename} not found in {base_dir}")
        continue

    dataset_key = filename.replace("dataset_", "").replace(".csv", "")  # e.g. "T3"

    print(f"Processing {dataset_key}: {dataset_path}")

    stats = analyze_dataset(dataset_path)
    stats["Dataset"] = dataset_key
    stats["Remarks"] = remarks.get(dataset_key, "")
    stats["Laser emitter setup"] = laser_emittor.get(dataset_key, "")

    summary_rows.append(stats)

# ---------------------------------------------------------
# BUILD SUMMARY TABLE
# ---------------------------------------------------------

summary_df = pd.DataFrame(summary_rows)

summary_df = summary_df[
    [
        "Dataset",
        "Rows",
        "Micrometer Height Range",
        "Emitter Distance Range",
        "Num Conditions",
        "Samples/cond (min)",
        "Samples/cond (max)",
        "Samples/cond (mean)",
        "Raw Time (min)",
        "Res Overhead (min)",
        "Total Time (min)",
        "Laser emitter setup",
        "Remarks",
    ]
]

# Round time and mean columns
summary_df["Raw Time (min)"] = summary_df["Raw Time (min)"].round(2)
summary_df["Res Overhead (min)"] = summary_df["Res Overhead (min)"].round(2)
summary_df["Total Time (min)"] = summary_df["Total Time (min)"].round(2)
summary_df["Samples/cond (mean)"] = summary_df["Samples/cond (mean)"].round(2)

# ---------------------------------------------------------
# SAVE CSV
# ---------------------------------------------------------

summary_df.to_csv(summary_output_path, index=False)
print("\nSummary saved to:", summary_output_path)

print(summary_df)
