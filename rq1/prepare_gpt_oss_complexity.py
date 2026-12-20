import pandas as pd
from pathlib import Path

# --------------------------------------------------
# Paths
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

RESULTS_FILE = (
    ROOT / "results" / "gpt_oss_120b" / "evaluation_results.csv"
)

COMPLEXITY_FILE = (
    ROOT / "scripts" / "data_analysis" / "complexity_by_task.csv"
)

OUTPUT_FILE = (
    ROOT / "results" / "gpt_oss_120b" / "gpt_oss_120b_complexity.csv"
)

# --------------------------------------------------
# Load data
# --------------------------------------------------

results_df = pd.read_csv(RESULTS_FILE, dtype={"task_id": str})
complexity_df = pd.read_csv(COMPLEXITY_FILE, dtype={"task_id": str})

print(f"Loaded {len(results_df)} evaluation results.")
print(f"Loaded {len(complexity_df)} complexity measurements.")

# --------------------------------------------------
# Identify complexity column
# --------------------------------------------------

complexity_candidates = [
    "cyclomatic_complexity",
    "groundtruth_cyclomatic_complexity",
    "cyclo_complexity_groundtruth",
    "mean_cyclomatic_complexity",
    "complexity",
]

complexity_column = next(
    (col for col in complexity_candidates if col in complexity_df.columns),
    None
)

if complexity_column is None:
    raise ValueError(
        "Could not identify the complexity column.\n"
        f"Available columns: {list(complexity_df.columns)}"
    )

if "task_id" not in complexity_df.columns:
    raise ValueError(
        "The complexity file must contain a task_id column."
    )

# Rename complexity column for consistent output
complexity_df = complexity_df[
    ["task_id", complexity_column]
].rename(
    columns={complexity_column: "cyclomatic_complexity"}
)

# Check for duplicate task IDs
if complexity_df["task_id"].duplicated().any():
    duplicates = complexity_df.loc[
        complexity_df["task_id"].duplicated(keep=False), "task_id"
    ].unique()

    raise ValueError(
        f"Duplicate task IDs found in complexity file: {duplicates}"
    )

# --------------------------------------------------
# Extract requested result columns
# --------------------------------------------------

required_columns = [
    "task_id",
    "function_name",
    "status",
    "correct",
]

missing_columns = [
    col for col in required_columns
    if col not in results_df.columns
]

if missing_columns:
    raise ValueError(f"Missing result columns: {missing_columns}")

output_df = results_df[required_columns].copy()

# --------------------------------------------------
# Merge ground-truth complexity
# --------------------------------------------------

output_df = output_df.merge(
    complexity_df,
    on="task_id",
    how="left",
    validate="many_to_one"
)

# --------------------------------------------------
# Report matching information
# --------------------------------------------------

unmatched = output_df["cyclomatic_complexity"].isna()

print("\nMerge summary:")
print(f"Total evaluations: {len(output_df)}")
print(f"Matched complexity: {(~unmatched).sum()}")
print(f"Unmatched complexity: {unmatched.sum()}")

if unmatched.any():
    print("\nUnmatched task IDs:")
    print(
        output_df.loc[unmatched, "task_id"]
        .drop_duplicates()
        .to_string(index=False)
    )

# --------------------------------------------------
# Save output
# --------------------------------------------------

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

output_df.to_csv(OUTPUT_FILE, index=False)

print(f"\nSaved output to: {OUTPUT_FILE}")
print("\nPreview:")
print(output_df.head(10).to_string(index=False))