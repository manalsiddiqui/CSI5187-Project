import re
import ast
import csv
import json
import subprocess
import tempfile
import textwrap
import uuid
import time

from pathlib import Path
from collections import Counter

import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent

IMAGE = "rq1-evaluator:1.0"
TIMEOUT = 60

with (ROOT / "data/baseline_tests/manifest.json").open(encoding="utf-8") as f:
    manifest = {
        row["task_id"]: row
        for row in json.load(f)
    }

with (ROOT / "results/rq1_generations_filtered.jsonl").open(encoding="utf-8") as f:
    generations = [
        json.loads(line)
        for line in f
        if line.strip()
    ]

results = []

for i, row in enumerate(generations, 1):

    task = manifest[row["task_id"]]
    function = task["function_name"]

    print(
        f"[{i}/{len(generations)}]",
        function,
        row["order_id"],
        "Run:", row["repetition"],
        flush=True
    )

    record = {
        "task_id": row["task_id"],
        "function_name": function,
        "order_id": row["order_id"],
        "repetition": row["repetition"],
        "model": row["returned_model"],
        "status": "",
        "correct": "",
        "execution_time": "",
        "stdout": "",
        "stderr": ""
    }

    start = time.monotonic()

    try:
        source = (
            ROOT.parent / task["test_file"]
        ).read_text(encoding="utf-8", errors="replace")

        original_tree = ast.parse(source)

        targets = [
            node for node in ast.walk(original_tree)
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            )
            and node.name == function
        ]

        if len(targets) != 1:
            raise ValueError("Ambiguous original function")

        target = targets[0]

        # Select a code block containing the target definition.
        raw = row["raw_response"]

        blocks = re.findall(
            r"^[ \t]*```(?:python|py)?[ \t]*\n(.*?)^[ \t]*```[ \t]*$",
            raw,
            re.DOTALL | re.MULTILINE | re.IGNORECASE
        )

        candidates = []

        for block in blocks:
            try:
                tree = ast.parse(textwrap.dedent(block))
            except SyntaxError:
                continue

            matches = [
                node for node in ast.walk(tree)
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef)
                )
                and node.name == function
            ]

            if len(matches) == 1:
                candidates.append(block)

        selected_code = (
            candidates[0]
            if len(candidates) == 1
            else row["generated_code"]
        )

        try:
            generated_tree = ast.parse(
                textwrap.dedent(selected_code)
            )
        except SyntaxError as error:
            record["status"] = "syntax_error"
            record["correct"] = 0
            record["stderr"] = str(error)
            results.append(record)
            continue

        generated_functions = [
            node for node in ast.walk(generated_tree)
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            )
        ]

        matching = [
            node for node in generated_functions
            if node.name == function
        ]

        if len(matching) == 1:
            replacement = matching[0]
        elif len(generated_functions) == 1:
            replacement = generated_functions[0]
            replacement.name = function
        else:
            record["status"] = "extraction_error"
            record["correct"] = 0
            results.append(record)
            continue

        # Preserve the original test file.
        # Replace only the target function.

        lines = source.splitlines(keepends=True)

        first_line = min(
            [target.lineno] +
            [d.lineno for d in target.decorator_list]
        ) - 1

        last_line = target.end_lineno

        indent = " " * target.col_offset

        replacement_text = textwrap.indent(
            ast.unparse(replacement),
            indent
        ) + "\n"

        # Preserve generated imports without executing
        # unrelated top-level statements.

        imports = [
            ast.unparse(node)
            for node in generated_tree.body
            if isinstance(node, (ast.Import, ast.ImportFrom))
        ]

        if imports:
            import_lines = [
                ast.parse(statement).body[0]
                for statement in imports
            ]

            if any(
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
                for node in import_lines
            ):
                raise ValueError(
                    "Future imports require manual review"
                )

            replacement.body = (
                import_lines + replacement.body
            )

            ast.fix_missing_locations(replacement)

            replacement_text = textwrap.indent(
                ast.unparse(replacement),
                indent
            ) + "\n"

        helpers = [
            node for node in generated_tree.body
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            )
            and node is not replacement
        ]

        if helpers:
            if target.col_offset != 0:
                raise ValueError(
                    "Class method helpers require review"
                )

            existing_names = {
                node.name for node in original_tree.body
                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                )
            }

            if any(h.name in existing_names for h in helpers):
                raise ValueError("Helper name collision")

            helper_text = "\\n\\n".join(
                ast.unparse(node) for node in helpers
            ).replace("\\n", "\n")

            replacement_text = (
                helper_text + "\n\n" + replacement_text
            )

        modified = (
            "".join(lines[:first_line])
            + replacement_text
            + "".join(lines[last_line:])
        )

        ast.parse(modified)

        with tempfile.TemporaryDirectory(
            dir=ROOT / "data"
        ) as directory:

            path = Path(directory) / "test_task.py"
            path.write_text(modified, encoding="utf-8")
            path.chmod(0o644)

            name = "rq1-eval-" + uuid.uuid4().hex[:12]

            command = [
                "docker", "run", "--rm",
                "--name", name,
                "--network", "none",
                "--memory", "512m",
                "--cpus", "1",
                "--pids-limit", "64",
                "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges",
                "--read-only",
                "--tmpfs",
                "/tmp:rw,noexec,nosuid,size=64m",
                "--mount",
                f"type=bind,source={path},"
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

            try:
                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=TIMEOUT
                )

                record["stdout"] = result.stdout
                record["stderr"] = result.stderr

                if result.returncode == 0:
                    record["status"] = "passed"
                    record["correct"] = 1
                elif result.returncode in (125, 126, 127):
                    record["status"] = "environment_error"
                else:
                    record["status"] = "failed"
                    record["correct"] = 0

            except subprocess.TimeoutExpired:

                record["status"] = "timeout"
                record["correct"] = 0

                subprocess.run(
                    ["docker", "rm", "-f", name],
                    capture_output=True
                )

    except Exception as error:
        record["status"] = "preparation_error"
        record["stderr"] = str(error)

    record["execution_time"] = round(
        time.monotonic() - start, 3
    )

    results.append(record)

    print("  Status:", record["status"])
    print("  Correct:", record["correct"])
    print("  Test output:", record["stdout"])
    print("  Errors:", record["stderr"])

output = ROOT / "results/pilot_evaluation.csv"

with output.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(
        f, fieldnames=results[0].keys()
    )
    writer.writeheader()
    writer.writerows(results)

print("\nEVALUATION SUMMARY")

for status, count in Counter(
    row["status"] for row in results
).items():
    print(status, ":", count)

print("\nSaved to:", output)
