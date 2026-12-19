
from pathlib import Path

import pandas as pd
from scipy.stats import pearsonr, spearmanr


ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "scripts" / "data_analysis"
    / "gpt4_complexity_correctness_merged.csv"
)

OUTPUT_DIR = ROOT / "scripts" / "data_analysis"

TASK_OUTPUT = OUTPUT_DIR / "gpt4_rq1_task_level.csv"
CC_OUTPUT = OUTPUT_DIR / "gpt4_rq1_by_complexity.csv"
BAND_OUTPUT = OUTPUT_DIR / "gpt4_rq1_by_complexity_band.csv"


def assign_complexity_band(cc):
    if cc <= 3:
        return "Low"
    elif cc <= 7:
        return "Medium"
    else:
        return "High"


def main():
    df = pd.read_csv(INPUT_FILE, low_memory=False)

    # Keep only valid correctness outcomes.
    valid = df[df["test_result"].isin(["Passed", "Failed"])].copy()

    # Convert outcomes into binary correctness values.
    valid["correct"] = (valid["test_result"] == "Passed").astype(int)

    # Aggregate repeated prompt configurations at the task level.
    task_level = (
        valid.groupby("task_id")
        .agg(
            cyclomatic_complexity=("cyclomatic_complexity", "first"),
            sloc=("sloc", "first"),
            function_lines=("function_lines", "first"),
            evaluated_configurations=("correct", "count"),
            passed_count=("correct", "sum"),
            correctness_rate=("correct", "mean"),
        )
        .reset_index()
    )

    task_level["failed_count"] = (
        task_level["evaluated_configurations"]
        - task_level["passed_count"]
    )

    task_level["complexity_band"] = (
        task_level["cyclomatic_complexity"]
        .apply(assign_complexity_band)
    )

    task_level.to_csv(TASK_OUTPUT, index=False)

    # Summary for every exact cyclomatic complexity value.
    by_cc = (
        task_level.groupby("cyclomatic_complexity")
        .agg(
            task_count=("task_id", "count"),
            mean_correctness_rate=("correctness_rate", "mean"),
            std_correctness_rate=("correctness_rate", "std"),
            median_correctness_rate=("correctness_rate", "median"),
            mean_sloc=("sloc", "mean"),
        )
        .reset_index()
        .sort_values("cyclomatic_complexity")
    )

    by_cc.to_csv(CC_OUTPUT, index=False)

    # Summary for the provisional complexity bands.
    band_order = ["Low", "Medium", "High"]

    by_band = (
        task_level.groupby("complexity_band")
        .agg(
            task_count=("task_id", "count"),
            mean_correctness_rate=("correctness_rate", "mean"),
            std_correctness_rate=("correctness_rate", "std"),
            median_correctness_rate=("correctness_rate", "median"),
            mean_cc=("cyclomatic_complexity", "mean"),
            mean_sloc=("sloc", "mean"),
        )
        .reindex(band_order)
        .reset_index()
    )

    by_band.to_csv(BAND_OUTPUT, index=False)

    # Correlations: each observation is one unique task.
    pearson_r, pearson_p = pearsonr(
        task_level["cyclomatic_complexity"],
        task_level["correctness_rate"],
    )

    spearman_r, spearman_p = spearmanr(
        task_level["cyclomatic_complexity"],
        task_level["correctness_rate"],
    )

    print("RQ1: Function Complexity vs. Code Correctness")
    print("=" * 55)

    print("\nTask-level dataset:")
    print("Unique tasks:", len(task_level))
    print(
        "Mean correctness rate:",
        f"{task_level['correctness_rate'].mean():.4f}",
    )

    print("\nCorrectness by complexity band:")
    print(
        by_band.to_string(
            index=False,
            formatters={
                "mean_correctness_rate": "{:.4f}".format,
                "std_correctness_rate": "{:.4f}".format,
                "median_correctness_rate": "{:.4f}".format,
                "mean_cc": "{:.2f}".format,
                "mean_sloc": "{:.2f}".format,
            },
        )
    )

    print("\nPearson correlation:")
    print(f"r = {pearson_r:.4f}")
    print(f"p-value = {pearson_p:.6g}")

    print("\nSpearman correlation:")
    print(f"rho = {spearman_r:.4f}")
    print(f"p-value = {spearman_p:.6g}")

    print("\nOutput files:")
    print(TASK_OUTPUT)
    print(CC_OUTPUT)
    print(BAND_OUTPUT)


if __name__ == "__main__":
    main()
