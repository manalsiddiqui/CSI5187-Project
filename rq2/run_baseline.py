import json
import csv
import subprocess
import time
import uuid

from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

MANIFEST = (
    ROOT / "rq2/data/baseline_tests/manifest.json"
)

OUTPUT = ROOT / "rq2/results/baseline_results.csv"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

IMAGE = "rq2-evaluator:1.0"
TIMEOUT = 60

with MANIFEST.open() as f:
    tasks = json.load(f)

results = []

for i, task in enumerate(tasks, 1):

    task_id = task["task_id"]
    function = task["function_name"]

    print(
        f"[{i}/{len(tasks)}] {function}",
        flush=True
    )

    record = {
        "task_id": task_id,
        "function_name": function,
        "project": task["project"],
        "test_type": task["test_type"],
        "status": "",
        "return_code": "",
        "execution_time": "",
        "stdout": "",
        "stderr": ""
    }

    if task["status"] != "prepared":
        record["status"] = "not_prepared"
        results.append(record)
        continue

    source = ROOT / task["test_file"]

    if not source.is_file():
        record["status"] = "environment_error"
        record["stderr"] = "Test file missing"
        results.append(record)
        continue

    container_name = "rq2-" + uuid.uuid4().hex[:12]

    command = [
        "docker", "run", "--rm",
        "--name", container_name,
        "--network", "none",
        "--memory", "512m",
        "--cpus", "1",
        "--pids-limit", "64",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--mount",
        f"type=bind,source={source},"
        "target=/evaluation/test_task.py,readonly",
        IMAGE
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

    start = time.monotonic()

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=TIMEOUT
        )

        record["return_code"] = result.returncode
        record["stdout"] = result.stdout
        record["stderr"] = result.stderr

        if result.returncode == 0:
            record["status"] = "passed"
        elif result.returncode in (125, 126, 127):
            record["status"] = "environment_error"
        else:
            record["status"] = "failed"

    except subprocess.TimeoutExpired:

        record["status"] = "timeout"

        subprocess.run(
            ["docker", "rm", "-f", container_name],
            capture_output=True
        )

    except Exception as error:

        record["status"] = "environment_error"
        record["stderr"] = str(error)

    record["execution_time"] = round(
        time.monotonic() - start, 3
    )

    results.append(record)

    print(
        "  Result:", record["status"],
        "| Time:", record["execution_time"], "s",
        flush=True
    )

with OUTPUT.open("w", newline="", encoding="utf-8") as f:

    writer = csv.DictWriter(
        f, fieldnames=results[0].keys()
    )

    writer.writeheader()
    writer.writerows(results)

print("\nBASELINE RESULTS")
print("=" * 40)

for status, count in Counter(
    row["status"] for row in results
).items():
    print(status, ":", count)

print("\nTotal tasks:", len(results))

print("\nFAILED OR UNAVAILABLE TASKS:")

for row in results:
    if row["status"] != "passed":
        print(
            row["function_name"],
            "|", row["status"],
            "|", row["stderr"][-400:]
        )

print("\nResults saved to:", OUTPUT)
