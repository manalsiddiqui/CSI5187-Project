import csv
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "figures"
OUTPUT.mkdir(exist_ok=True)

with (ROOT / "results/pilot_evaluation.csv").open() as f:
    rows = list(csv.DictReader(f))

orders = sorted({r["order_id"] for r in rows})
functions = sorted({r["function_name"] for r in rows})

matrix = defaultdict(lambda: defaultdict(list))

for row in rows:
    matrix[row["function_name"]][row["order_id"]].append(
        int(row["correct"])
    )

labels = ["Original", "Signature\nfirst", "Few-shot\nfirst",
          "Packages\nfirst", "CoT\nfirst"]

# Figure 1: Pass@1 by prompt order

rates = [
    100 * np.mean([
        int(r["correct"]) for r in rows
        if r["order_id"] == order
    ])
    for order in orders
]

fig, ax = plt.subplots(figsize=(8, 4.5))

bars = ax.bar(labels, rates, color="#4472C4")

ax.bar_label(bars, fmt="%.2f%%", padding=4)
ax.set_ylim(0, 100)
ax.set_ylabel("Pass@1 (%)")
ax.set_xlabel("Prompt ordering configuration")
ax.set_title("Code Correctness by Prompt Ordering")

ax.axhline(
    rates[0],
    linestyle="--",
    color="gray",
    label="Original ordering"
)

ax.legend()
ax.grid(axis="y", alpha=0.2)

fig.tight_layout()
fig.savefig(OUTPUT / "rq2_prompt_order.png", dpi=300)
fig.savefig(OUTPUT / "rq2_prompt_order.pdf")
plt.close(fig)

# Figure 2: Function-level heatmap

values = np.array([
    [
        sum(matrix[function][order])
        for order in orders
    ]
    for function in functions
])

fig, ax = plt.subplots(figsize=(8, 5.5))

image = ax.imshow(
    values,
    cmap="RdYlGn",
    vmin=0,
    vmax=3,
    aspect="auto"
)

ax.set_xticks(range(5), ["O1", "O2", "O3", "O4", "O5"])
ax.set_yticks(range(len(functions)), functions)

for i in range(len(functions)):
    for j in range(5):
        ax.text(
            j, i,
            f"{values[i, j]}/3",
            ha="center",
            va="center"
        )

fig.colorbar(
    image,
    ax=ax,
    ticks=[0, 1, 2, 3],
    label="Successful repetitions"
)

ax.set_title("Function Correctness Across Prompt Orders")
ax.set_xlabel("Prompt ordering configuration")

fig.tight_layout()
fig.savefig(OUTPUT / "rq2_correctness_heatmap.png", dpi=300)
fig.savefig(OUTPUT / "rq2_correctness_heatmap.pdf")
plt.close(fig)

# Figure 3: Correctness by function

function_rates = [
    100 * np.mean([
        int(r["correct"]) for r in rows
        if r["function_name"] == function
    ])
    for function in functions
]

fig, ax = plt.subplots(figsize=(8, 5.5))

bars = ax.barh(functions, function_rates, color="#4472C4")

ax.bar_label(bars, fmt="%.1f%%", padding=4)
ax.set_xlim(0, 115)
ax.set_xlabel("Pass@1 (%)")
ax.set_title("Code Generation Correctness by Function")
ax.grid(axis="x", alpha=0.2)

fig.tight_layout()
fig.savefig(OUTPUT / "rq2_function_correctness.png", dpi=300)
fig.savefig(OUTPUT / "rq2_function_correctness.pdf")
plt.close(fig)

print("All research figures generated successfully.")

for path in sorted(OUTPUT.glob("rq2_*")):
    print(path)
