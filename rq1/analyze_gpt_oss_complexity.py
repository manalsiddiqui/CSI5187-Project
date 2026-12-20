
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.stats import pearsonr, spearmanr

# ==================================================
# PATHS
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "results" / "gpt_oss_120b" /
    "gpt_oss_120b_complexity.csv"
)

OUTPUT_DIR = (
    ROOT / "results" / "gpt_oss_120b" /
    "analysis"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ==================================================
# LOAD AND PREPARE DATA
# ==================================================

df = pd.read_csv(INPUT_FILE)

required_columns = [
    "task_id",
    "function_name",
    "status",
    "correct",
    "cyclomatic_complexity"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

df["correct"] = pd.to_numeric(df["correct"], errors="coerce")
df["cyclomatic_complexity"] = pd.to_numeric(
    df["cyclomatic_complexity"], errors="coerce"
)

# Only evaluations with an actual correctness result
valid_df = df.dropna(
    subset=["correct", "cyclomatic_complexity"]
).copy()

valid_df["correct"] = valid_df["correct"].astype(int)

# ==================================================
# 1. OVERALL RESULTS
# ==================================================

total = len(df)
valid_count = len(valid_df)
passed = (valid_df["correct"] == 1).sum()
failed = (valid_df["correct"] == 0).sum()
preparation_errors = (df["status"] == "preparation_error").sum()

pass_rate = passed / valid_count * 100 if valid_count else 0

summary = []

summary.append("GPT-OSS-120B COMPLEXITY ANALYSIS")
summary.append("=" * 45)

summary.append("\n1. OVERALL RESULTS")
summary.append("-" * 45)
summary.append(f"Total evaluations: {total}")
summary.append(f"Valid evaluations: {valid_count}")
summary.append(f"Passed: {passed}")
summary.append(f"Failed: {failed}")
summary.append(f"Preparation errors: {preparation_errors}")
summary.append(f"Pass rate: {pass_rate:.2f}%")

# ==================================================
# 2. COMPLEXITY STATISTICS
# ==================================================

complexity = valid_df["cyclomatic_complexity"]

summary.append("\n2. COMPLEXITY STATISTICS")
summary.append("-" * 45)
summary.append(f"Mean: {complexity.mean():.2f}")
summary.append(f"Median: {complexity.median():.2f}")
summary.append(f"Minimum: {complexity.min()}")
summary.append(f"Maximum: {complexity.max()}")
summary.append(f"Standard deviation: {complexity.std():.2f}")

# ==================================================
# 3. CORRECTNESS BY COMPLEXITY
# ==================================================

by_complexity = (
    valid_df.groupby("cyclomatic_complexity")
    .agg(
        total=("correct", "size"),
        passed=("correct", "sum"),
        pass_rate=("correct", "mean")
    )
    .reset_index()
)

by_complexity["pass_rate"] *= 100

summary.append("\n3. CORRECTNESS BY COMPLEXITY")
summary.append("-" * 45)
summary.append(by_complexity.to_string(index=False))

# ==================================================
# 4. COMPLEXITY OF PASSED VS FAILED FUNCTIONS
# ==================================================

by_status = (
    valid_df.groupby("status")["cyclomatic_complexity"]
    .agg(["count", "mean", "median", "std", "min", "max"])
)

summary.append("\n4. COMPLEXITY BY EVALUATION STATUS")
summary.append("-" * 45)
summary.append(by_status.to_string())

# ==================================================
# 5. CORRELATIONS
# ==================================================

summary.append("\n5. CORRELATION ANALYSIS")
summary.append("-" * 45)

if valid_count >= 3 and complexity.nunique() > 1:
    pearson_r, pearson_p = pearsonr(
        valid_df["cyclomatic_complexity"],
        valid_df["correct"]
    )

    spearman_rho, spearman_p = spearmanr(
        valid_df["cyclomatic_complexity"],
        valid_df["correct"]
    )

    summary.append(f"Pearson correlation: r = {pearson_r:.4f}, p = {pearson_p:.4f}")
    summary.append(f"Spearman correlation: rho = {spearman_rho:.4f}, p = {spearman_p:.4f}")
else:
    summary.append("Insufficient variation or observations for correlation.")

# ==================================================
# 6. SAVE TEXT SUMMARY
# ==================================================

summary_text = "\n".join(summary)

print(summary_text)

summary_file = OUTPUT_DIR / "statistics_summary.txt"
summary_file.write_text(summary_text, encoding="utf-8")

# ==================================================
# 7. PLOT: OVERALL PASS / FAIL COUNTS
# ==================================================

status_counts = valid_df["status"].value_counts().reindex(
    ["passed", "failed"], fill_value=0
)

plt.figure(figsize=(7, 5))
plt.bar(status_counts.index, status_counts.values)
plt.title("GPT-OSS-120B: Overall Evaluation Results")
plt.xlabel("Evaluation status")
plt.ylabel("Number of evaluations")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "overall_results.png", dpi=300)
plt.close()

# ==================================================
# 8. PLOT: PASS RATE BY COMPLEXITY
# ==================================================

plt.figure(figsize=(8, 5))

plt.bar(
    by_complexity["cyclomatic_complexity"],
    by_complexity["pass_rate"]
)

plt.title("Pass Rate by Cyclomatic Complexity")
plt.xlabel("Ground-truth cyclomatic complexity")
plt.ylabel("Pass rate (%)")
plt.xticks(by_complexity["cyclomatic_complexity"])
plt.ylim(0, 100)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "pass_rate_by_complexity.png", dpi=300)
plt.close()

# ==================================================
# 9. PLOT: COMPLEXITY BY STATUS
# ==================================================

plt.figure(figsize=(7, 5))

passed_complexity = valid_df.loc[
    valid_df["correct"] == 1, "cyclomatic_complexity"
]

failed_complexity = valid_df.loc[
    valid_df["correct"] == 0, "cyclomatic_complexity"
]

plt.boxplot(
    [passed_complexity, failed_complexity],
    tick_labels=["Passed", "Failed"]
)

plt.title("Ground-Truth Complexity by Evaluation Result")
plt.xlabel("Evaluation result")
plt.ylabel("Cyclomatic complexity")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "complexity_by_status.png", dpi=300)
plt.close()

print(f"\nAnalysis complete. Results saved to:\n{OUTPUT_DIR}")
