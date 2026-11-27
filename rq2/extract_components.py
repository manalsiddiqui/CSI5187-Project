import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "CodePromptEval/CodePromptEval.csv"
OUTPUT = ROOT / "rq2/data/prompt_components.json"

TECHNIQUES = [
    "is_few_shot",
    "is_chain_of_thought",
    "is_persona",
    "is_packages",
    "is_signature"
]

INSTRUCTION = "Respond with a Python function in one code block."

PERSONA = (
    "As a software developer who follows best coding "
    "practices for maintainability such as avoiding "
    "code smells and writing simple and clean code,"
)

COT = (
    "Think carefully and logically, "
    "explaining your answer step by step."
)

SIGNATURE_MARKER = "The function signature is:"

PACKAGE_MARKERS = [
    "The function has access",
    "The method does not use any packages.",
    "The function does not use any libraries."
]

with SOURCE.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

full_prompts = [
    row for row in rows
    if all(
        row[t].strip().lower() == "true"
        for t in TECHNIQUES
    )
]

extracted = []
failed = []

for row in full_prompts:

    try:
        prompt = row["prompt"]
        task = row["zero_shot_prompt"].strip()

        instruction_start = prompt.index(INSTRUCTION)
        persona_start = prompt.index(PERSONA)
        cot_start = prompt.index(COT)

        task_start = prompt.index(
            task, cot_start + len(COT)
        )

        few_shot_start = task_start + len(task)

        signature_start = prompt.index(
            SIGNATURE_MARKER, few_shot_start
        )

        package_start = min(
            prompt.index(marker, signature_start)
            for marker in PACKAGE_MARKERS
            if marker in prompt[signature_start:]
        )

        positions = [
            instruction_start,
            persona_start,
            cot_start,
            task_start,
            few_shot_start,
            signature_start,
            package_start
        ]

        assert positions == sorted(positions)

        components = {
            "instruction": prompt[
                :persona_start
            ],
            "persona": prompt[
                persona_start:cot_start
            ],
            "chain_of_thought": prompt[
                cot_start:task_start
            ],
            "task_description": prompt[
                task_start:few_shot_start
            ],
            "few_shot": prompt[
                few_shot_start:signature_start
            ],
            "signature": prompt[
                signature_start:package_start
            ],
            "packages": prompt[
                package_start:
            ]
        }

        reconstructed = "".join(components.values())

        assert reconstructed == prompt
        assert all(
            value.strip()
            for value in components.values()
        )

        extracted.append({
            "task_id": row["task_id"],
            "combination_id": row["combination_id"],
            "original_prompt": prompt,
            "components": components,
            "function_name": row["function_name"],
            "level": row["level"],
            "project": row["project"],
            "test_file_path": row["test_file_path"]
        })

    except Exception as error:
        failed.append({
            "task_id": row["task_id"],
            "error": repr(error)
        })

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", encoding="utf-8") as f:
    json.dump(extracted, f, indent=2)

print("Total dataset rows:", len(rows))
print("Full prompts:", len(full_prompts))
print("Successfully extracted:", len(extracted))
print("Failed extractions:", len(failed))

if extracted:
    print("\nFIRST EXTRACTED SAMPLE\n")

    for name, content in extracted[0]["components"].items():
        print(f"{name.upper()}:")
        print(content)
        print()

if failed:
    print("\nFAILED TASKS:")
    for item in failed:
        print(item)

print("\nSaved to:", OUTPUT)
