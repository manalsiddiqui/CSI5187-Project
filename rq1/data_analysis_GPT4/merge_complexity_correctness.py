
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

EVALUATION_FILE = (
    ROOT / "results" / "gpt4" / "evaluation_results"
    / "gpt4_evaluation_codereval_v14_analysis.csv"
)

COMPLEXITY_FILE = (
    ROOT / "scripts" / "data_analysis"
    / "complexity_by_task.csv"
)

OUTPUT_FILE = (
    ROOT / "scripts" / "data_analysis"
    / "gpt4_complexity_correctness_merged.csv"
)

# Load the two datasets
evaluation = pd.read_csv(EVALUATION_FILE, low_memory=False)
complexity = pd.read_csv(COMPLEXITY_FILE)

# Normalize task IDs to strings for a safe merge
evaluation["task_id"] = evaluation["task_id"].astype(str)
complexity["task_id"] = complexity["task_id"].astype(str)

# Merge complexity onto every evaluation row
merged = evaluation.merge(
    complexity[
        [
            "task_id",
            "cyclomatic_complexity",
            "sloc",
            "function_lines",
        ]
    ],
    on="task_id",
    how="left",
    validate="many_to_one",
    indicator=True,
)

# Report merge quality
print("Evaluation rows:", len(evaluation))
print("Complexity rows:", len(complexity))
print("Merged rows:", len(merged))
print("Unique task IDs:", merged["task_id"].nunique())
print("Unique prompt configurations:", merged["combination_id"].nunique())

print("\nMerge status:")
print(merged["_merge"].value_counts())

print("\nCorrectness outcome values:")
print(merged["test_result"].value_counts(dropna=False))

print("\nMissing complexity values:")
print(merged["cyclomatic_complexity"].isna().sum())

# Remove merge indicator and save
merged.drop(columns=["_merge"]).to_csv(OUTPUT_FILE, index=False)

print("\nMerged dataset saved to:")
print(OUTPUT_FILE)
