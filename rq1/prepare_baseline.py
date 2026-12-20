import csv
import json
import ast
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATASET = ROOT / "CodePromptEval/CodePromptEval.csv"

TESTS = (
    ROOT / "benchmarks/CoderEval/tests/"
    "record_testcases_map_python.json"
)

OUTPUT = ROOT / "rq1/data/baseline_tests"
OUTPUT.mkdir(parents=True, exist_ok=True)

with DATASET.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

with TESTS.open(encoding="utf-8") as f:
    tests = json.load(f)

tasks = {}

for row in rows:
    if row["level"] == "self_contained":
        tasks[row["task_id"]] = row

manifest = []

for task_id, row in sorted(tasks.items()):

    source = tests.get(task_id)

    record = {
        "task_id": task_id,
        "function_name": row["function_name"],
        "project": row["project"],
        "test_name": row["test_name"],
        "level": row["level"],
        "test_type": (
            "pytest" if row["test_name"]
            else "main"
        ),
        "status": "prepared"
    }

    if not isinstance(source, str) or not source.strip():
        record["status"] = "missing_test"

    else:
        try:
            tree = ast.parse(source)

            matches = [
                node for node in ast.walk(tree)
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef)
                )
                and node.name == row["function_name"]
            ]

            record["function_matches"] = len(matches)

            if len(matches) > 1:
                reference_tree = ast.parse(
                    textwrap.dedent(row["groundtruth_code"])
                )

                reference_functions = [
                    node for node in ast.walk(reference_tree)
                    if isinstance(
                        node, (ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                    and node.name == row["function_name"]
                ]

                if len(reference_functions) == 1:
                    reference_ast = ast.dump(
                        reference_functions[0],
                        include_attributes=False
                    )

                    matches = [
                        node for node in matches
                        if ast.dump(
                            node,
                            include_attributes=False
                        ) == reference_ast
                    ]

            record["resolved_matches"] = len(matches)

            if len(matches) == 1:
                record["start_line"] = matches[0].lineno
                record["end_line"] = matches[0].end_lineno
                record["indentation"] = matches[0].col_offset

            if len(matches) != 1:
                record["status"] = "ambiguous_function"
            else:
                target = OUTPUT / f"test_{task_id}.py"
                target.write_text(source, encoding="utf-8")
                record["test_file"] = str(
                    target.relative_to(ROOT)
                )

        except SyntaxError as e:
            record["status"] = "syntax_error"
            record["error"] = str(e)

    manifest.append(record)

with (OUTPUT / "manifest.json").open("w") as f:
    json.dump(manifest, f, indent=2)

print("Self-contained tasks:", len(tasks))

from collections import Counter

print("\nPreparation results:")

for status, count in Counter(
    row["status"] for row in manifest
).items():
    print(status, ":", count)

print("\nTest types:")

for kind, count in Counter(
    row["test_type"] for row in manifest
).items():
    print(kind, ":", count)

print("\nTASK DETAILS:")

for row in manifest:
    print(
        row["function_name"],
        "|", row["test_type"],
        "|", row["status"]
    )

print("\nSaved to:", OUTPUT)
