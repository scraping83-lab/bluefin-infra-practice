"""Estimate the monthly cost of infra/main.tf and compare it with the base revision."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import hcl2

TF_FILE = "infra/main.tf"
PRICING_FILE = "infra/pricing.json"


def value(raw):
    """The parser may hand back a one-item list, and keeps the quotes on strings."""
    if isinstance(raw, list):
        raw = raw[0]
    if isinstance(raw, str):
        raw = raw.strip('"')
    return raw


def monthly_cost(resources, pricing):
    rows = []
    total = 0.0
    for block in resources.get("resource", []):
        for raw_kind, named in block.items():
            kind = value(raw_kind)
            for raw_name, body in named.items():
                name = value(raw_name)
                if kind == "aws_instance":
                    size = value(body["instance_type"])
                    count = int(value(body.get("count", 1)))
                elif kind == "aws_db_instance":
                    size = value(body["instance_class"])
                    count = 1
                else:
                    continue
                cost = pricing[kind].get(size, 0.0) * count
                total += cost
                rows.append((f"{kind}.{name}", size, count, cost))
    return total, rows


def base_cost(revision):
    if not revision:
        return 0.0
    try:
        text = subprocess.check_output(["git", "show", f"{revision}:{TF_FILE}"], text=True)
    except subprocess.CalledProcessError:
        return 0.0
    return monthly_cost(hcl2.loads(text), PRICING)[0]


parser = argparse.ArgumentParser()
parser.add_argument("--base", default="")
args = parser.parse_args()

PRICING = json.loads(Path(PRICING_FILE).read_text())
BUDGET = PRICING.pop("budget_monthly_total")
current, rows = monthly_cost(hcl2.loads(Path(TF_FILE).read_text()), PRICING)
previous = base_cost(args.base)

print("| resource | size | count | monthly |")
print("|---|---|---|---|")
for name, size, count, cost in rows:
    print(f"| {name} | {size} | {count} | ${cost:.2f} |")
print(f"\nPrevious: ${previous:.2f}   Current: ${current:.2f}   Change: ${current - previous:+.2f}")

if current > BUDGET:
    print(f"FAIL: ${current:.2f} exceeds the ${BUDGET:.2f} monthly budget")
    sys.exit(1)
print(f"PASS: within the ${BUDGET:.2f} monthly budget")
