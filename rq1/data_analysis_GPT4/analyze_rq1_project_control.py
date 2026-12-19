
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf


ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "scripts" / "data_analysis"
    / "gpt4_complexity_correctness_merged.csv"
)

OUTPUT_FILE = (
    ROOT / "scripts" / "data_analysis"
    / "gpt4_rq1_project_control_results.csv"
)


def main():
    df = pd.read_csv(INPUT_FILE, low_memory=False)

    # Exclude missing correctness outcomes.
    df = df[df["test_result"].isin(["Passed", "Failed"])].copy()

    # Binary outcome: 1 = Passed, 0 = Failed.
    df["correct"] = (df["test_result"] == "Passed").astype(int)

    # Convert categorical predictors to strings.
    df["combination_id"] = df["combination_id"].astype(str)
    df["project"] = df["project"].astype(str)
    df["task_id"] = df["task_id"].astype(str)

    print("RQ1: Logistic Regression with Project Control")
    print("=" * 55)
    print("Valid observations:", len(df))
    print("Unique tasks:", df["task_id"].nunique())
    print("Prompt configurations:", df["combination_id"].nunique())
    print("Projects:", df["project"].nunique())

    # Model controls for prompt configuration and project.
    model = smf.glm(
        formula=(
            "correct ~ cyclomatic_complexity "
            "+ C(combination_id) "
            "+ C(project)"
        ),
        data=df,
        family=sm.families.Binomial(),
    )

    result = model.fit(
        cov_type="cluster",
        cov_kwds={"groups": df["task_id"]},
    )

    # Extract complexity effect.
    coefficient = result.params["cyclomatic_complexity"]
    p_value = result.pvalues["cyclomatic_complexity"]

    ci_lower, ci_upper = result.conf_int().loc[
        "cyclomatic_complexity"
    ]

    odds_ratio = np.exp(coefficient)
    odds_ratio_lower = np.exp(ci_lower)
    odds_ratio_upper = np.exp(ci_upper)

    # Effect for a 5-point increase in complexity.
    odds_ratio_5 = np.exp(coefficient * 5)
    odds_ratio_5_lower = np.exp(ci_lower * 5)
    odds_ratio_5_upper = np.exp(ci_upper * 5)

    print("\nComplexity effect:")
    print(f"Coefficient: {coefficient:.6f}")
    print(f"Odds ratio per 1 CC point: {odds_ratio:.4f}")
    print(
        "95% CI for OR:",
        f"[{odds_ratio_lower:.4f}, {odds_ratio_upper:.4f}]",
    )
    print(f"P-value: {p_value:.6g}")

    print("\nOdds ratio for a 5-point increase in CC:")
    print(f"OR: {odds_ratio_5:.4f}")
    print(
        "95% CI:",
        f"[{odds_ratio_5_lower:.4f}, {odds_ratio_5_upper:.4f}]",
    )

    print("\nModel information:")
    print(f"Deviance: {result.deviance:.4f}")
    print(f"AIC: {result.aic:.4f}")

    # Export the complexity effect.
    summary = pd.DataFrame(
        [
            {
                "coefficient": coefficient,
                "odds_ratio_per_CC": odds_ratio,
                "OR_95CI_lower": odds_ratio_lower,
                "OR_95CI_upper": odds_ratio_upper,
                "p_value": p_value,
                "OR_per_5_CC": odds_ratio_5,
                "OR_per_5_CC_95CI_lower": odds_ratio_5_lower,
                "OR_per_5_CC_95CI_upper": odds_ratio_5_upper,
                "observations": len(df),
                "unique_tasks": df["task_id"].nunique(),
                "prompt_configurations": df["combination_id"].nunique(),
                "projects": df["project"].nunique(),
                "AIC": result.aic,
                "deviance": result.deviance,
            }
        ]
    )

    summary.to_csv(OUTPUT_FILE, index=False)

    print("\nResults saved to:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
