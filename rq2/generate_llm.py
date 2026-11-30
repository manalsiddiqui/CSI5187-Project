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

OUTPUT = ROOT / "results/pilot_generations.jsonl"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],
    base_url="https://api.groq.com/openai/v1",
    timeout=90.0,
    max_retries=0
)

with (ROOT / "data/pilot_prompts.csv").open() as f:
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


completed = set()

if OUTPUT.exists():
    with OUTPUT.open() as f:
        for line in f:
            row = json.loads(line)

            completed.add((
                row["task_id"],
                row["order_id"],
                row["repetition"]
            ))

jobs = [
    (row, repetition)
    for row in prompts
    for repetition in range(1, REPETITIONS + 1)
]

random.Random(SEED).shuffle(jobs)

pending = [
    (row, repetition)
    for row, repetition in jobs
    if (
        row["task_id"],
        row["order_id"],
        repetition
    ) not in completed
]

if not args.full:
    pending = pending[:args.limit]

print("Model:", MODEL)
print("Completed requests:", len(completed))
print("Requests this session:", len(pending))

for i, (row, repetition) in enumerate(pending, 1):

    print(
        f"[{i}/{len(pending)}]",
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

        print("  Tokens:", record["total_tokens"])
        print("  Time:", record["execution_time"], "s")
        print("  Finish:", record["finish_reason"])

        time.sleep(20)

        if not args.full:
            print("\nGENERATED CODE:")
            print(code)

    except Exception as error:
        print("API ERROR:", str(error))
        break

print("\nResults saved to:", OUTPUT)
