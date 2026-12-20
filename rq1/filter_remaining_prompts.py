import json
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCE_CSV = ROOT / "data/remaining_original_prompts.csv"
SOURCE_JSONL = ROOT / "results/rq1_generations.jsonl"

DEDUPLICATED_JSONL = ROOT / "results/rq1_generations_deduplicated.jsonl"
OUTPUT_CSV = ROOT / "data/remaining_original_prompts2.csv"


# --------------------------------------------------
# 1. Deduplicate JSONL by task_id
# --------------------------------------------------

seen_task_ids = set()
unique_records = []

total_records = 0
duplicate_records = 0

with SOURCE_JSONL.open(encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue

        total_records += 1
        record = json.loads(line)

        task_id = str(record["task_id"])

        if task_id in seen_task_ids:
            duplicate_records += 1
            continue

        seen_task_ids.add(task_id)
        unique_records.append(record)


# Save deduplicated JSONL
with DEDUPLICATED_JSONL.open("w", encoding="utf-8") as f:
    for record in unique_records:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# --------------------------------------------------
# 2. Filter original CSV using deduplicated JSONL
# --------------------------------------------------

generated_task_ids = seen_task_ids

remaining_rows = []
original_count = 0

with SOURCE_CSV.open(encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames

    for row in reader:
        original_count += 1

        if str(row["task_id"]) not in generated_task_ids:
            remaining_rows.append(row)


# Save remaining prompts to a NEW CSV
with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(remaining_rows)


# --------------------------------------------------
# 3. Print summary
# --------------------------------------------------

print("\n========== RESULTS ==========")

print(f"Original JSONL records:       {total_records}")
print(f"Duplicate records removed:    {duplicate_records}")
print(f"Unique JSONL records:         {len(unique_records)}")

print(f"\nOriginal CSV prompts:         {original_count}")
print(f"Already generated tasks:     {len(generated_task_ids)}")
print(f"Remaining prompts:            {len(remaining_rows)}")

print("\nOutput files:")
print(f"Deduplicated JSONL: {DEDUPLICATED_JSONL}")
print(f"Remaining CSV:     {OUTPUT_CSV}")

print("\nProcessing completed successfully.")