import csv
import itertools
from fractions import Fraction
from collections import defaultdict

with open("rq2/results/pilot_evaluation.csv") as f:
    rows = list(csv.DictReader(f))

matrix = defaultdict(lambda: defaultdict(list))
orders = sorted({r["order_id"] for r in rows})

for row in rows:
    matrix[row["task_id"]][row["order_id"]].append(
        int(row["correct"])
    )

assert len(rows) == 150
assert len(matrix) == 10
assert len(orders) == 5

counts = []

for task, data in sorted(matrix.items()):
    assert all(len(data[o]) == 3 for o in orders)
    counts.append(tuple(sum(data[o]) for o in orders))

observed = [
    sum(row[i] for row in counts)
    for i in range(5)
]

def statistic(totals):
    return sum(
        (5 * x - sum(totals)) ** 2
        for x in totals
    )

observed_stat = statistic(observed)

# Constant rows do not affect differences
# between prompt orders.

variable = [
    row for row in counts
    if len(set(row)) > 1
]

constant = [
    row for row in counts
    if len(set(row)) == 1
]

base = [
    sum(row[i] for row in constant)
    for i in range(5)
]

permutations = [
    sorted(set(itertools.permutations(row)))
    for row in variable
]

total = 0
extreme = 0

for combination in itertools.product(*permutations):

    totals = [
        base[i] + sum(row[i] for row in combination)
        for i in range(5)
    ]

    total += 1

    if statistic(totals) >= observed_stat:
        extreme += 1

p_value = extreme / total

print("RQ2 STATISTICAL ANALYSIS")
print("=" * 50)
print("Functions:", len(counts))
print("Generations:", len(rows))
print("Prompt orders:", len(orders))
print("Functions with varying outcomes:", len(variable))
print("Observed statistic:", observed_stat)
print("Exact permutations:", total)
print("Extreme permutations:", extreme)
print("Exact p-value:", Fraction(extreme, total))
print("Decimal p-value:", round(p_value, 6))
print("Significance threshold: 0.05")

if p_value < 0.05:
    print("Decision: Reject null hypothesis")
else:
    print("Decision: Fail to reject null hypothesis")

print("\nPASS@1 BY ORDER")

for order, count in zip(orders, observed):
    print(order, f"{count}/30", f"{count/30:.2%}")
