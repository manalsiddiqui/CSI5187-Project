import json
import csv
from pathlib import Path

# Paths
ROOT = Path(__file__).resolve().parent.parent

GENERATIONS_FILE = ROOT / "rq1/results/rq1_generations.jsonl"
SOURCE_CSV = ROOT / "CodePromptEval/CodePromptEval.csv"
OUTPUT_FILE = ROOT / "rq1/results/rq1_generations_prepared.jsonl"

# Prompt configuration: zero-shot, few-shot, CoT, persona, packages, signature
TARGET_COMBINATION = [False, True, True, True, True, True]


def read_jsonl(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_source_csv(file_path):
    with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    generations = read_jsonl(GENERATIONS_FILE)
    source_rows = read_source_csv(SOURCE_CSV)

    # Index original dataset rows by task_id and prompt combination
    source_lookup = {}

    for row in source_rows:
        task_id = str(row["task_id"])

        combination = [
            str(row[col]).strip().lower() == "true"
            for col in [
                "is_zero_shot",
                "is_few_shot",
                "is_chain_of_thought",
                "is_persona",
                "is_packages",
                "is_signature"
            ]
        ]

        if combination == TARGET_COMBINATION:
            source_lookup[task_id] = row

    prepared = []
    missing = []

    for generation in generations:
        task_id = str(generation["task_id"])
        generated_code = generation["generated_code"]

        source_row = source_lookup.get(task_id)

        if source_row is None:
            missing.append(task_id)
            continue

        output_row = {
            "task_id": task_id,
            "combination": TARGET_COMBINATION,
            "prompt": source_row["prompt"],
            "groundtruth_code": source_row["groundtruth_code"],
            "tests": source_row["tests"],
            "generated_code": generated_code
        }

        prepared.append(output_row)

    # Write prepared JSONL
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for row in prepared:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Input generations: {len(generations)}")
    print(f"Successfully matched: {len(prepared)}")
    print(f"Missing task IDs: {len(missing)}")
    print(f"Output: {OUTPUT_FILE}")

    if missing:
        print("\nMissing task IDs:")
        for task_id in missing:
            print(task_id)


if __name__ == "__main__":
    main()