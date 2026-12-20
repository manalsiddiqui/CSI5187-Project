import csv
import json
import re
import time
import argparse
import random

from pathlib import Path
from datetime import datetime, timezone
import os
from openai import OpenAI

ROOT = Path(__file__).resolve().parent

MODEL = "openai/gpt-oss-120b"
TEMPERATURE = 0.2
MAX_TOKENS = 2048
REPETITIONS = 3
SEED = 42

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=1)
parser.add_argument("--full", action="store_true")
args = parser.parse_args()

OUTPUT = ROOT / "results/rq1_generations_deduplicated.jsonl"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    timeout=90.0,
    max_retries=0
)

with (ROOT / "data/remaining_original_prompts.csv").open(
    encoding="utf-8", newline=""
) as f:
    prompts = list(csv.DictReader(f))


def extract_code(response):
    match = re.search(
        r"```python\s*\n(.*?)```",
        response,
        re.DOTALL | re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    match = re.search(
        r"```\s*\n(.*?)```",
        response,
        re.DOTALL
    )

    if match:
        return match.group(1).strip()

    return response.strip()


# --------------------------------------------------
# 1. Load task IDs already used
# --------------------------------------------------

used_task_ids = set()

if OUTPUT.exists():
    with OUTPUT.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            row = json.loads(line)
            used_task_ids.add(str(row["task_id"]))


# --------------------------------------------------
# 2. Build jobs without reusing task IDs
# --------------------------------------------------

# Only include tasks that have never appeared in the JSONL.
available_prompts = [
    row for row in prompts
    if str(row["task_id"]) not in used_task_ids
]

# Generate repetitions for each available task.
jobs = [
    (row, repetition)
    for row in available_prompts
    for repetition in range(1, REPETITIONS + 1)
]

random.Random(SEED).shuffle(jobs)

# Limit the number of tasks, not individual API requests.
if not args.full:
    jobs = jobs[:args.limit * REPETITIONS]


# --------------------------------------------------
# 3. Generate prompts
# --------------------------------------------------

print("Model:", MODEL)
print("Previously used task IDs:", len(used_task_ids))
print("Available task IDs:", len(available_prompts))
print("Tasks this session:", len(jobs) // REPETITIONS)
print("API requests this session:", len(jobs))


# Track tasks used during this session.
session_task_ids = set()

for i, (row, repetition) in enumerate(jobs, 1):

    task_id = str(row["task_id"])

    print(
        f"[{i}/{len(jobs)}]",
        row["function_name"],
        row["order_id"],
        "Run:", repetition,
        flush=True
    )

    start = time.monotonic()

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": row["prompt"]
                }
            ],
            temperature=TEMPERATURE,
            top_p=1,
            max_completion_tokens=MAX_TOKENS,
            reasoning_effort="low"
        )

        raw = response.choices[0].message.content or ""
        code = extract_code(raw)

        record = {
            "task_id": row["task_id"],
            "function_name": row["function_name"],
            "order_id": row["order_id"],
            "repetition": repetition,
            "requested_model": MODEL,
            "provider": "Groq",
            "reasoning_effort": "low",
            "returned_model": response.model,
            "response_id": response.id,
            "system_fingerprint": getattr(
                response, "system_fingerprint", None
            ),
            "temperature": TEMPERATURE,
            "top_p": 1,
            "max_tokens": MAX_TOKENS,
            "prompt": row["prompt"],
            "raw_response": raw,
            "generated_code": code,
            "finish_reason": response.choices[0].finish_reason,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
            "execution_time": round(
                time.monotonic() - start, 3
            ),
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        }

        with OUTPUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

        # Mark the task as used immediately after saving.
        session_task_ids.add(task_id)
        used_task_ids.add(task_id)

        print("  Tokens:", record["total_tokens"])
        print("  Time:", record["execution_time"], "s")
        print("  Finish:", record["finish_reason"])

        # Only wait between repetitions of the same task.
        # All repetitions are intentionally retained.
        if repetition < REPETITIONS:
            time.sleep(20)

        if not args.full:
            print("\nGENERATED CODE:")
            print(code)

    except Exception as error:
        print("API ERROR:", str(error))
        break

print("\nResults saved to:", OUTPUT)
print("New task IDs used:", len(session_task_ids))
print("Total task IDs used:", len(used_task_ids))
print("Remaining unused task IDs:", len(prompts) - len(used_task_ids))