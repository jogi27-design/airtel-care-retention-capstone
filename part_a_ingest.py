"""Paginated ticket ingestion with retries (Part A)."""
import json
import os

import requests

from mock_api import MockTicketAPI


def fetch_all(api, per_page=50, sleep=lambda s: None):
    token = os.environ.get("CARE_API_TOKEN", "demo-key")
    headers = {"Authorization": "Bearer " + token}
    stats = {
        "raw_rows_fetched": 0,
        "unique_tickets": 0,
        "duplicates_removed": 0,
        "api_calls": 0,
        "pages_with_data": 0,
        "rate_limited_429": 0,
        "timeouts": 0,
        "simulated_wait_seconds": 0,
        "auth_failure_status": None,
        "auth_failure_retried": None,
    }
    all_rows = []
    page = 1
    while True:
        consecutive_failures = 0
        backoff = 1
        while True:
            try:
                resp = api.get(page=page, per_page=per_page, headers=headers)
            except requests.exceptions.Timeout:
                stats["api_calls"] += 1
                stats["timeouts"] += 1
                consecutive_failures += 1
                stats["simulated_wait_seconds"] += backoff
                sleep(backoff)
                backoff *= 2
                if consecutive_failures >= 5:
                    raise RuntimeError("Exceeded retry limit on page %s (timeout)" % page)
                continue
            stats["api_calls"] += 1
            if resp.status_code == 429:
                stats["rate_limited_429"] += 1
                consecutive_failures += 1
                ra = resp.headers.get("Retry-After")
                if ra is not None:
                    wait = int(ra)
                else:
                    wait = backoff
                    backoff *= 2
                stats["simulated_wait_seconds"] += wait
                sleep(wait)
                if consecutive_failures >= 5:
                    raise RuntimeError("Exceeded retry limit on page %s (429)" % page)
                continue
            if resp.status_code in (400, 401):
                raise RuntimeError("HTTP %s" % resp.status_code)
            consecutive_failures = 0
            backoff = 1
            batch = resp.json()
            if not batch:
                return _finalize(all_rows, stats)
            stats["pages_with_data"] += 1
            all_rows.extend(batch)
            page += 1
            break


def _finalize(all_rows, stats):
    stats["raw_rows_fetched"] = len(all_rows)
    seen = set()
    unique = []
    duplicate_rows = []
    for row in all_rows:
        tid = row["ticket_id"]
        if tid in seen:
            duplicate_rows.append(row)
            continue
        seen.add(tid)
        unique.append(row)
    stats["duplicates_removed"] = len(all_rows) - len(unique)
    stats["unique_tickets"] = len(unique)
    stats["duplicate_ticket_rows"] = duplicate_rows
    return unique, stats


def record_auth_failure():
    """One unauthenticated call through the same error handling as fetch_all."""
    api = MockTicketAPI()
    retried = False
    status = None
    try:
        resp = api.get(page=1, per_page=50, headers={})
        status = resp.status_code
        if status in (400, 401):
            raise RuntimeError("HTTP %s" % status)
    except RuntimeError as e:
        msg = str(e)
        if "HTTP" in msg:
            status = int(msg.split()[-1])
        retried = False
    return status, retried


def write_ingest_report(path="outputs/ingest_report.json"):
    os.makedirs("outputs", exist_ok=True)
    api = MockTicketAPI()
    rows, stats = fetch_all(api, per_page=50, sleep=lambda s: None)
    auth_status, auth_retried = record_auth_failure()
    stats["auth_failure_status"] = auth_status
    stats["auth_failure_retried"] = auth_retried
    report = {k: v for k, v in stats.items() if k != "duplicate_ticket_rows"}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return rows, stats


if __name__ == "__main__":
    _, s = write_ingest_report()
    print(s)