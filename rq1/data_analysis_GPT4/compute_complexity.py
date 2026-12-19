import ast
import csv
import textwrap
from pathlib import Path

from radon.complexity import cc_visit
from radon.raw import analyze


ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT / "CodePromptEval" / "CodePromptEval.csv"
OUTPUT_FILE = ROOT / "scripts" / "data_analysis" / "complexity_by_task.csv"
ERROR_FILE = ROOT / "scripts" / "data_analysis" / "complexity_errors.csv"


def calculate_complexity(code, function_name):
    """Calculate cyclomatic complexity and SLOC for a reference function."""

    code = textwrap.dedent(code)

    # Parse the code to locate the target function.
    tree = ast.parse(code)

    target_functions = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == function_name
    ]

    if not target_functions:
        raise ValueError(
            f"Function '{function_name}' not found in reference code."
        )

    # Select the matching function.
    function_node = target_functions[0]

    # Extract only the target function's source lines.
    lines = code.splitlines()
    function_code = "\n".join(
        lines[function_node.lineno - 1 : function_node.end_lineno]
    )

    # Compute cyclomatic complexity.
    complexity_results = cc_visit(function_code)

    matching_complexities = [
        result.complexity
        for result in complexity_results
        if result.name == function_name
    ]

    if not matching_complexities:
        raise ValueError(
            f"Radon could not calculate complexity for '{function_name}'."
        )

    cyclomatic_complexity = matching_complexities[0]

    # Compute raw source metrics for the isolated function.
    raw_metrics = analyze(function_code)

    return {
        "cyclomatic_complexity": cyclomatic_complexity,
        "sloc": raw_metrics.sloc,
        "function_lines": function_node.end_lineno - function_node.lineno + 1,
    }


def main():
    unique_tasks = {}
    errors = []

    with open(INPUT_FILE, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            task_id = row["task_id"]

            # Keep one row per task.
            if task_id in unique_tasks:
                continue

            unique_tasks[task_id] = row

    results = []

    for task_id, row in unique_tasks.items():
        try:
            metrics = calculate_complexity(
                row["groundtruth_code"],
                row["function_name"],
            )

            results.append({
                "task_id": task_id,
                "function_name": row["function_name"],
                "project": row["project"],
                "cyclomatic_complexity": metrics["cyclomatic_complexity"],
                "sloc": metrics["sloc"],
                "function_lines": metrics["function_lines"],
            })

        except Exception as error:
            errors.append({
                "task_id": task_id,
                "function_name": row["function_name"],
                "error": str(error),
            })

    # Save complexity results.
    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # Save errors for inspection.
    with open(ERROR_FILE, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["task_id", "function_name", "error"],
        )
        writer.writeheader()
        writer.writerows(errors)

    print(f"Unique tasks found: {len(unique_tasks)}")
    print(f"Successfully analyzed: {len(results)}")
    print(f"Errors: {len(errors)}")
    print(f"Results saved to: {OUTPUT_FILE}")
    print(f"Errors saved to: {ERROR_FILE}")


if __name__ == "__main__":
    main()