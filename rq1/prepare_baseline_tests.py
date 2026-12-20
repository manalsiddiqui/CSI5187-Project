import csv
import json
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

SOURCE_CSV = ROOT / "rq1/data/original_prompts.csv"

REPOS_ROOT = Path(
    r"C:\Users\maxim\Documents\GitHub\CodePromptEval"
    r"\benchmarks\CoderEval\CoderEval\home\travis\builds\repos"
)

OUTPUT = ROOT / "rq1/data/baseline_tests"
OUTPUT.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 1. Load original prompts
# --------------------------------------------------

with SOURCE_CSV.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))


# --------------------------------------------------
# 2. Prepare test files
# --------------------------------------------------

manifest = []

for row in rows:

    task_id = row["task_id"]
    test_file_path = row["test_file_path"]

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

    # Check whether a test file path exists.
    if not test_file_path or not test_file_path.strip():
        record["status"] = "missing_test"

    else:
        try:
            # Construct the original test file path.
            relative_path = Path(
                test_file_path.strip().replace("\\", "/")
            )

            if relative_path.is_absolute():
                record["status"] = "invalid_path"

            else:
                source = REPOS_ROOT / relative_path

                if not source.is_file():
                    record["status"] = "missing_test"
                    record["source_test_file"] = str(source)

                else:
                    # Copy and rename using the task ID.
                    target = OUTPUT / f"{task_id}.py"

                    shutil.copy2(source, target)

                    record["source_test_file"] = str(source)
                    record["test_file"] = str(
                        target.relative_to(ROOT)
                    )

        except Exception as e:
            record["status"] = "copy_error"
            record["error"] = str(e)

    manifest.append(record)


# --------------------------------------------------
# 3. Save manifest
# --------------------------------------------------

with (OUTPUT / "manifest.json").open(
    "w", encoding="utf-8"
) as f:
    json.dump(manifest, f, indent=2)


# --------------------------------------------------
# 4. Print preparation statistics
# --------------------------------------------------

print("Total prompts:", len(rows))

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


# --------------------------------------------------
# 5. Print individual task details
# --------------------------------------------------

print("\nTASK DETAILS:")

for row in manifest:
    print(
        row["task_id"],
        "|", row["function_name"],
        "|", row["test_type"],
        "|", row["status"]
    )

print("\nSaved to:", OUTPUT)
