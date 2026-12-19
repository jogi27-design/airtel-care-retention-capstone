"""Ticket record validation (Part A). SCHEMA is fixed — do not rename fields."""
import re
from datetime import datetime

CITIES = {
    "Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Chennai", "Kolkata", "Pune", "Jaipur",
}
CATEGORIES = {"billing", "router", "roaming", "sim", "cancellation", "other"}
CHANNELS = {"app", "call", "store"}
PRIORITIES = {"Low", "Medium", "High"}

SCHEMA = {
    "ticket_id": {"type": str, "pattern": r"^T\d{4}$"},
    "subscriber_id": {"type": str, "pattern": r"^S\d{4}$"},
    "created_at": {"type": str, "iso_datetime": True},
    "category": {"type": str, "enum": CATEGORIES},
    "channel": {"type": str, "enum": CHANNELS},
    "priority": {"type": str, "enum": PRIORITIES},
    "city": {"type": str, "enum": CITIES},
    "agent_id": {"type": str, "pattern": r"^A\d{2}$"},
    "resolution_hours": {"type": (int, float, type(None))},
    "text": {"type": str, "min_length": 1},
}


def validate_record(record):
    """Return a list of error strings (empty if valid)."""
    errors = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    for field, spec in SCHEMA.items():
        if field not in record:
            errors.append("missing field %s" % field)
            continue
        val = record[field]
        allowed = spec["type"]
        if not isinstance(val, allowed):
            errors.append("%s: wrong type" % field)
            continue
        if field == "resolution_hours":
            if val is not None and float(val) <= 0:
                errors.append("%s: must be positive or null" % field)
            continue
        if val is None:
            errors.append("%s: cannot be null" % field)
            continue
        if spec.get("min_length") and len(str(val).strip()) < spec["min_length"]:
            errors.append("%s: too short" % field)
        if "pattern" in spec and not re.match(spec["pattern"], str(val)):
            errors.append("%s: bad format" % field)
        if "enum" in spec and str(val) not in spec["enum"]:
            errors.append("%s: not in allowed set" % field)
        if spec.get("iso_datetime"):
            try:
                datetime.fromisoformat(str(val))
            except ValueError:
                errors.append("%s: not ISO datetime" % field)
    return errors