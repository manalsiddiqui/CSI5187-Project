import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MANIFEST_PATH = ROOT / "rq1/data/baseline_tests/manifest.json"
GENERATIONS_PATH = ROOT / "rq1/results/rq1_generations.jsonl"
OUTPUT_PATH = ROOT / "rq1/results/rq1_generations_filtered.jsonl"

# Load task IDs from manifest.json
with MANIFEST_PATH.open("r", encoding="utf-8") as f:
    manifest = json.load(f)

manifest_task_ids = {
    row["task_id"]
    for row in manifest
}

print(f"Task IDs in manifest: {len(manifest_task_ids)}")

# Filter generations using the manifest task IDs
matched = 0
total = 0

with GENERATIONS_PATH.open("r", encoding="utf-8") as infile, \
     OUTPUT_PATH.open("w", encoding="utf-8") as outfile:

    for line in infile:
        if not line.strip():
            continue

        total += 1
        row = json.loads(line)

        if row["task_id"] in manifest_task_ids:
            outfile.write(json.dumps(row, ensure_ascii=False) + "\n")
            matched += 1

print(f"Total generation rows: {total}")
print(f"Matched rows: {matched}")
print(f"Excluded rows: {total - matched}")
print(f"Output saved to: {OUTPUT_PATH}")