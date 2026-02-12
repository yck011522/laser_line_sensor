import pandas as pd
from pathlib import Path

# -------------------------------------------
# Scan all datasets T1..T8 for resolutions
# -------------------------------------------

data_dir = (Path.cwd() / "Data" / "2025-11-01").resolve()
analysis_dir = (Path.cwd() / "Analysis").resolve()
analysis_dir.mkdir(parents=True, exist_ok=True)

dataset_names = [f"dataset_T{i}.csv" for i in range(1, 9)]

records = []

for fname in dataset_names:
    path = data_dir / fname
    if not path.exists():
        print(f"WARNING: {fname} not found in {data_dir}")
        continue

    df = pd.read_csv(path, usecols=["resolution", "width", "height"])
    # Unique combinations in this file
    unique = df.drop_duplicates(subset=["resolution", "width", "height"])
    for _, row in unique.iterrows():
        records.append(
            (
                row["resolution"],
                int(row["width"]),
                int(row["height"]),
                fname,
            )
        )

# Build DataFrame of all unique (resolution, width, height)
if records:
    res_df = pd.DataFrame(
        records, columns=["Resolution", "Width", "Height", "SourceDataset"]
    )
    # Deduplicate across datasets, but keep one example source
    res_df = (
        res_df.sort_values(["Height", "Width", "Resolution", "SourceDataset"])
              .drop_duplicates(subset=["Resolution", "Width", "Height"], keep="first")
              .reset_index(drop=True)
    )

    out_path = analysis_dir / "resolutions_found.csv"
    res_df.to_csv(out_path, index=False)
    print("\nFound resolutions:")
    print(res_df)
    print(f"\nSaved to: {out_path}")
else:
    print("No resolution info found in any dataset.")
