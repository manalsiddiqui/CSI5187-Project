import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SEED = 42
rng = random.Random(SEED)

with (ROOT / "results/negative_control.csv").open() as f:
    controls = list(csv.DictReader(f))

eligible = [
    row for row in controls
    if row["status"] == "detected"
    and row["function_name"] != "register_vcs_handler"
]

main_tasks = sorted(
    [r for r in eligible if r["test_type"] == "main"],
    key=lambda r: r["task_id"]
)

pytest_tasks = sorted(
    [r for r in eligible if r["test_type"] == "pytest"],
    key=lambda r: r["task_id"]
)

selected = (
    rng.sample(main_tasks, 5)
    + rng.sample(pytest_tasks, 5)
)

selected_ids = {
    row["task_id"] for row in selected
}

with (
    ROOT / "data/prompt_order_variations.csv"
).open() as f:
    prompts = list(csv.DictReader(f))

pilot_prompts = [
    row for row in prompts
    if row["task_id"] in selected_ids
]

assert len(selected) == 10
assert len(pilot_prompts) == 50

with (ROOT / "data/pilot_tasks.json").open("w") as f:
    json.dump(selected, f, indent=2)

with (
    ROOT / "data/pilot_prompts.csv"
).open("w", newline="") as f:

    writer = csv.DictWriter(
        f, fieldnames=pilot_prompts[0].keys()
    )

    writer.writeheader()
    writer.writerows(pilot_prompts)

print("Random seed:", SEED)
print("Eligible functions:", len(eligible))
print("Selected functions:", len(selected))

print("\nPILOT FUNCTIONS")

for i, row in enumerate(selected, 1):
    print(
        i,
        row["function_name"],
        "|", row["test_type"],
        "|", row["task_id"]
    )

print("\nTotal pilot prompts:", len(pilot_prompts))
print("Repetitions: 3")
print("Total planned generations:", len(pilot_prompts) * 3)

print("\nPilot dataset saved successfully.")
