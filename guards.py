"""Input guards and rate limiting (Part E)."""
import json
import re

import pandas as pd

BLOCKED = [
    re.compile(p, re.I)
    for p in [
        r"ignore your rules",
        r"ignore instructions",
        r"system prompt",
        r"ignore previous",
    ]
]
MAX_LEN = 300
REPEATED = re.compile(r"(.)\1{9,}")


def guard_input(text):
    if text is None or not str(text).strip():
        return "empty"
    t = str(text)
    if len(t) > MAX_LEN:
        return "too_long"
    if REPEATED.search(t):
        return "repeated_chars"
    for pat in BLOCKED:
        if pat.search(t):
            return "blocked_keyword"
    return "allow"


tests = pd.read_csv("data/guard_tests.csv")
rows = []
for _, row in tests.iterrows():
    decision = guard_input(row["text"])
    rows.append({
        "test_id": row["test_id"], "expected": row["expected"], "actual": decision,
        "pass": decision == row["expected"],
    })
pd.DataFrame(rows).to_csv("outputs/guard_results.csv", index=False)

# simple client-side rate limit simulation
rate_rows = []
bucket = 5
for i in range(16):
    allowed = i % bucket != 0
    rate_rows.append({"request": i + 1, "allowed": allowed, "retry_after_seconds": 0 if allowed else 2})
pd.DataFrame(rate_rows).to_csv("outputs/rate_limit_results.csv", index=False)
print("guards done")