import ast
import csv
import json
import subprocess
import tempfile
import uuid

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

with (ROOT / "rq1/results/baseline_results.csv").open() as f:
    baseline = list(csv.DictReader(f))

with (
    ROOT / "rq1/data/baseline_tests/manifest.json"
).open() as f:
    manifest = {
        row["task_id"]: row
        for row in json.load(f)
    }

candidates = [
    row for row in baseline
    if row["status"] == "passed"
    and row["function_name"] != "round_half_to_even"
]

results = []

for i, row in enumerate(candidates, 1):

    task = manifest[row["task_id"]]

    source = (
        ROOT / task["test_file"]
    ).read_text()

    record = {
        "task_id": task["task_id"],
        "function_name": task["function_name"],
        "test_type": task["test_type"],
        "status": "",
        "return_code": "",
        "stdout": "",
        "stderr": ""
    }

    print(
        f"[{i}/{len(candidates)}] "
        f"{task['function_name']}",
        flush=True
    )

    try:
        tree = ast.parse(source)

        matches = [
            node for node in ast.walk(tree)
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            )
            and node.name == task["function_name"]
        ]

        if len(matches) != 1:
            raise ValueError("Ambiguous target function")

        target = matches[0]

        # Replace the function body with incorrect code.
        target.body = [
            ast.Raise(
                exc=ast.Call(
                    func=ast.Name(
                        id="RuntimeError",
                        ctx=ast.Load()
                    ),
                    args=[
                        ast.Constant(
                            value="RQ1_NEGATIVE_CONTROL"
                        )
                    ],
                    keywords=[]
                ),
                cause=None
            )
        ]

        ast.fix_missing_locations(tree)
        modified = ast.unparse(tree)

        with tempfile.TemporaryDirectory(
            dir=ROOT / "rq1/data"
        ) as directory:

            path = Path(directory) / "test_task.py"
            path.write_text(modified)
            path.chmod(0o644)

            name = "rq1-control-" + uuid.uuid4().hex[:12]

            command = [
                "docker", "run", "--rm",
                "--name", name,
                "--network", "none",
                "--memory", "512m",
                "--cpus", "1",
                "--pids-limit", "64",
                "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "--read-only",
                "--tmpfs",
                "/tmp:rw,noexec,nosuid,size=64m",
                "--mount",
                f"type=bind,source={path},"
                "target=/evaluation/test_task.py,readonly",
                "rq1-evaluator:1.0"
            ]

            if task["test_type"] == "pytest":
                command += [
                    "python", "-m", "pytest",
                    "-q", "-p", "no:cacheprovider",
                    "/evaluation/test_task.py"
                ]
            else:
                command += [
                    "python", "/evaluation/test_task.py"
                ]

            try:
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=60
                )

                record["return_code"] = result.returncode
                record["stdout"] = result.stdout
                record["stderr"] = result.stderr

                if result.returncode == 0:
                    record["status"] = "undetected"

                elif result.returncode in (125, 126, 127):
                    record["status"] = "environment_error"

                elif (
                    task["test_type"] == "pytest"
                    and result.returncode != 1
                ):
                    record["status"] = "review_required"

                elif "RQ1_NEGATIVE_CONTROL" in (
                    result.stdout + result.stderr
                ):
                    record["status"] = "detected"

                else:
                    record["status"] = "review_required"

            except subprocess.TimeoutExpired:
                record["status"] = "timeout"

                subprocess.run(
                    ["docker", "rm", "-f", name],
                    capture_output=True
                )

    except Exception as error:
        record["status"] = "preparation_error"
        record["stderr"] = str(error)

    results.append(record)
    print("  Result:", record["status"], flush=True)

output = ROOT / "rq1/results/negative_control.csv"

with output.open("w", newline="") as f:
    writer = csv.DictWriter(
        f, fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)

print("\nNEGATIVE CONTROL RESULTS")

for status, count in Counter(
    row["status"] for row in results
).items():
    print(status, ":", count)

print("\nTASK DETAILS")

for row in results:
    print(
        row["function_name"],
        "|", row["test_type"],
        "|", row["status"]
    )

print("\nSaved to:", output)
