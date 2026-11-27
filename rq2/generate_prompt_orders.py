import json
import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent

SOURCE = ROOT / "data/prompt_components.json"
OUTPUT = ROOT / "data/prompt_order_variations.csv"

ORDERS = {
    "O1_original": [
        "instruction",
        "persona",
        "chain_of_thought",
        "task_description",
        "few_shot",
        "signature",
        "packages"
    ],
    "O2_signature_first": [
        "instruction",
        "signature",
        "persona",
        "task_description",
        "chain_of_thought",
        "few_shot",
        "packages"
    ],
    "O3_few_shot_first": [
        "instruction",
        "few_shot",
        "signature",
        "task_description",
        "packages",
        "persona",
        "chain_of_thought"
    ],
    "O4_packages_first": [
        "instruction",
        "packages",
        "few_shot",
        "task_description",
        "signature",
        "chain_of_thought",
        "persona"
    ],
    "O5_cot_first": [
        "instruction",
        "chain_of_thought",
        "packages",
        "task_description",
        "persona",
        "few_shot",
        "signature"
    ]
}

with SOURCE.open(encoding="utf-8") as f:
    tasks = json.load(f)

results = []

for task in tasks:

    components = {
        key: value.strip()
        for key, value in task["components"].items()
    }

    for order_id, order in ORDERS.items():

        assert len(order) == len(components)
        assert set(order) == set(components)

        prompt = " ".join(
            components[name] for name in order
        )

        results.append({
            "task_id": task["task_id"],
            "order_id": order_id,
            "component_order": " | ".join(order),
            "prompt": prompt,
            "function_name": task["function_name"],
            "level": task["level"],
            "project": task["project"],
            "test_file_path": task["test_file_path"],
            "character_count": len(prompt),
            "word_count": len(prompt.split())
        })

# Validate experimental dataset
assert len(results) == len(tasks) * len(ORDERS)

assert len({
    (row["task_id"], row["order_id"])
    for row in results
}) == len(results)

# Verify equal character and word counts
for i in range(0, len(results), len(ORDERS)):

    group = results[i:i + len(ORDERS)]

    assert len({
        row["character_count"] for row in group
    }) == 1

    assert len({
        row["word_count"] for row in group
    }) == 1

    assert len({
        row["prompt"] for row in group
    }) == len(ORDERS)

with OUTPUT.open("w", encoding="utf-8", newline="") as f:

    writer = csv.DictWriter(
        f, fieldnames=results[0].keys()
    )

    writer.writeheader()
    writer.writerows(results)

print("Total functions:", len(tasks))
print("Prompt orders:", len(ORDERS))
print("Total generated prompts:", len(results))

print("\nPrompts per order:")

for name, count in Counter(
    row["order_id"] for row in results
).items():
    print(name, ":", count)

print("\nAll validation checks passed.")

print("\nSAMPLE PROMPT VARIATIONS")

for row in results[:len(ORDERS)]:
    print("\n" + "=" * 60)
    print(row["order_id"])
    print(row["prompt"])

print("\nSaved to:", OUTPUT)
