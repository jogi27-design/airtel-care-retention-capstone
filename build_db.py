"""Load cleaned CSVs into SQLite (Part B)."""
import csv
import os
import sqlite3

os.makedirs("data", exist_ok=True)
if os.path.exists("data/care.db"):
    os.remove("data/care.db")

con = sqlite3.connect("data/care.db")
con.execute("PRAGMA foreign_keys = ON")
con.executescript(open("schema.sql", encoding="utf-8").read())

loads = [
    ("plans", "data/plans.csv"),
    ("agents", "data/agents.csv"),
    ("subscribers", "data/clean/subscribers.csv"),
    ("monthly_usage", "data/clean/monthly_usage.csv"),
    ("tickets", "data/clean/tickets.csv"),
]
counts = []
for table, path in loads:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        continue
    cols = rows[0].keys()
    placeholders = ",".join("?" for _ in cols)
    con.executemany(
        "INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(cols), placeholders),
        [[r[c] for c in cols] for r in rows],
    )
    counts.append((table, len(rows)))

con.commit()
with open("outputs/db_counts.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["table", "row_count"])
    for table, n in counts:
        w.writerow([table, n])

failed = []
tests = [
    ("dup_subscriber", "INSERT INTO subscribers SELECT * FROM subscribers LIMIT 1"),
    ("bad_plan", "INSERT INTO subscribers (subscriber_id,name,phone,city,plan_id,contract,tenure_months,monthly_charges_inr,support_calls_30d,autopay,signup_date,churned,cancellation_reason,retention_offer_declined) VALUES ('S9999','X','9000000000','Delhi','P99','month-to-month',12,500,0,'No','2020-01-01',0,'',0)"),
    ("orphan_ticket", "INSERT INTO tickets (ticket_id,subscriber_id,created_at,category,channel,priority,city,agent_id,resolution_hours,text) VALUES ('T9999','S9999','2026-09-01T10:00:00','billing','app','Low','Delhi','A01',1.0,'x')"),
    ("bad_priority", "INSERT INTO tickets (ticket_id,subscriber_id,created_at,category,channel,priority,city,agent_id,resolution_hours,text) VALUES ('T9998','S0001','2026-09-01T10:00:00','billing','app','Urgent','Delhi','A01',1.0,'x')"),
    ("negative_usage", "INSERT INTO monthly_usage (subscriber_id,month,data_gb) VALUES ('S0001','2026-11',-1.0)"),
]
for name, sql in tests:
    try:
        con.execute(sql)
        con.commit()
        failed.append((name, "unexpected_success", ""))
    except sqlite3.Error as e:
        con.rollback()
        failed.append((name, "blocked", str(e).split(":")[0]))

with open("outputs/constraint_tests.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["test_name", "result", "detail"])
    w.writerows(failed)

con.close()
print("built data/care.db")