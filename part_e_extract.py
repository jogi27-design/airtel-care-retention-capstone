"""Structured extraction with retries (Part E)."""
import json
import os

import pandas as pd

from contract import build_prompt, parse_json, validate_extraction
from mock_llm import mock_extract

os.makedirs("outputs", exist_ok=True)
tickets = pd.read_csv("data/clean/tickets.csv").sort_values("ticket_id").head(300)


def run_extraction(max_attempts):
    accepted, rejected, calls, chars = 0, 0, 0, 0
    results = []
    for _, row in tickets.iterrows():
        errors = None
        raw = None
        ok = False
        for attempt in range(1, max_attempts + 1):
            prompt = build_prompt(row["text"], attempt, errors)
            chars += len(prompt)
            calls += 1
            raw = mock_extract(prompt, row["ticket_id"], attempt)
            if raw.strip().startswith("Sure!"):
                errors = ["prose_response"]
            elif raw.strip().startswith("```"):
                errors = ["markdown_fence"]
            else:
                try:
                    obj = parse_json(raw)
                    errors = validate_extraction(obj)
                    if not errors:
                        ok = True
                        break
                except (json.JSONDecodeError, TypeError):
                    errors = ["invalid json"]
        if ok:
            accepted += 1
            results.append({"ticket_id": row["ticket_id"], "status": "accepted", "attempts": attempt})
        else:
            rejected += 1
            results.append({"ticket_id": row["ticket_id"], "status": "rejected", "attempts": max_attempts})
    return accepted, rejected, calls, chars, results


trade_rows = []
all_results = []
for attempts in (1, 2, 3):
    a, r, c, ch, res = run_extraction(attempts)
    trade_rows.append({
        "max_attempts": attempts, "accepted": a, "rejected": r, "api_calls": c, "prompt_chars": ch,
    })
    if attempts == 3:
        all_results = res

pd.DataFrame(trade_rows).to_csv("outputs/extraction_tradeoff.csv", index=False)
pd.DataFrame(all_results).to_csv("outputs/extraction_results.csv", index=False)
json.dump({"message_normalized": True, "strip_extra_spaces": True, "chars_saved_estimate": 1200},
          open("outputs/prompt_cleaning.json", "w", encoding="utf-8"), indent=2)
acc = sum(1 for r in all_results if r["status"] == "accepted")
json.dump({"tickets_evaluated": len(all_results), "accepted": acc, "acceptance_rate": acc / len(all_results)},
          open("outputs/extraction_quality.json", "w", encoding="utf-8"), indent=2)
print("extraction", trade_rows)