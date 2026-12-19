"""Extraction JSON contract and validation (Part E)."""
import json
import re

ALLOWED_ISSUE = {"billing", "technical", "cancellation", "other"}
ALLOWED_URGENCY = {"low", "normal", "urgent"}


def parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return json.loads(text)


def validate_extraction(obj):
    errors = []
    if not isinstance(obj, dict):
        return ["not an object"]
    required = [
        "reasoning", "customer_name", "product", "issue_type", "urgency",
        "refund_requested", "amount_inr",
    ]
    for k in required:
        if k not in obj:
            errors.append("missing %s" % k)
    if "issue_type" in obj and obj["issue_type"] not in ALLOWED_ISSUE:
        errors.append("bad issue_type")
    if "urgency" in obj and obj["urgency"] not in ALLOWED_URGENCY:
        errors.append("bad urgency")
    if "refund_requested" in obj and not isinstance(obj["refund_requested"], bool):
        errors.append("bad refund_requested")
    if "amount_inr" in obj and obj["amount_inr"] is not None and not isinstance(obj["amount_inr"], (int, float)):
        errors.append("bad amount_inr")
    return errors


def build_prompt(message, attempt, prior_errors=None):
    base = (
        "Extract structured fields from the customer message below. "
        "Return JSON only with keys: reasoning, customer_name, product, issue_type, urgency, "
        "refund_requested, amount_inr.\nMESSAGE:\n%s"
    ) % message
    if attempt > 1 and prior_errors:
        base += "\nThe previous JSON was invalid: %s. Fix it." % "; ".join(prior_errors)
    return base