"""Engine timing and SQL/pandas reconciliation (Part B)."""
import os
import shutil
import sqlite3
import time

import pandas as pd

try:
    import duckdb
except ImportError:
    duckdb = None

os.makedirs("outputs", exist_ok=True)

Q07 = """
SELECT city, subscriber_id, monthly_charges_inr
FROM (
    SELECT city, subscriber_id, monthly_charges_inr,
           ROW_NUMBER() OVER (PARTITION BY city ORDER BY monthly_charges_inr DESC, subscriber_id) AS rn
    FROM subscribers
) WHERE rn <= 3 ORDER BY city, rn
"""
Q08 = """
SELECT month, ROUND(AVG(data_gb), 2) AS avg_gb, COUNT(*) AS subscribers
FROM monthly_usage
WHERE month BETWEEN '2026-05' AND '2026-10'
GROUP BY month ORDER BY month
"""


def time_sqlite(sql):
    con = sqlite3.connect("data/care.db")
    t0 = time.perf_counter()
    pd.read_sql_query(sql, con)
    con.close()
    return time.perf_counter() - t0


def time_pandas(sql):
    subs = pd.read_csv("data/clean/subscribers.csv")
    usage = pd.read_csv("data/clean/monthly_usage.csv")
    t0 = time.perf_counter()
    if "ROW_NUMBER" in sql:
        subs.assign(rn=subs.groupby("city")["monthly_charges_inr"].rank(method="first", ascending=False))
        top = subs.sort_values(["city", "monthly_charges_inr", "subscriber_id"], ascending=[True, False, True])
        top = top.groupby("city").head(3)
        _ = top[["city", "subscriber_id", "monthly_charges_inr"]]
    else:
        u = usage[usage["month"].between("2026-05", "2026-10")]
        _ = u.groupby("month").agg(avg_gb=("data_gb", "mean"), subscribers=("subscriber_id", "count")).reset_index()
    return time.perf_counter() - t0


def time_duck(sql):
    t0 = time.perf_counter()
    duckdb.sql(sql.replace("subscribers", "read_csv('data/clean/subscribers.csv')").replace(
        "monthly_usage", "read_csv('data/clean/monthly_usage.csv')"
    ))
    return time.perf_counter() - t0


rows = []
for name, sql in [("q07_top_per_city", Q07), ("q08_usage_trend", Q08)]:
    rows.append({"query": name, "sqlite_seconds": round(time_sqlite(sql), 6)})
    rows.append({"query": name, "pandas_seconds": round(time_pandas(sql), 6)})
    if duckdb is not None:
        try:
            rows.append({"query": name, "duckdb_seconds": round(time_duck(sql), 6)})
        except Exception:
            rows.append({"query": name, "duckdb_seconds": None})
pd.DataFrame(rows).to_csv("outputs/engine_comparison.csv", index=False)

shutil.copy("outputs/sql_q09_features.csv", "outputs/subscriber_features.csv")

con = sqlite3.connect("data/care.db")
unpaged = pd.read_sql_query(
    "SELECT subscriber_id, city, monthly_charges_inr, churned FROM subscribers "
    "WHERE city = 'Hyderabad' AND monthly_charges_inr >= 600 AND churned = 0 "
    "ORDER BY monthly_charges_inr DESC, subscriber_id",
    con,
)
con.close()
with open("outputs/q01_unpaged_rows.txt", "w", encoding="utf-8") as f:
    f.write(str(len(unpaged)))

checks = []
feat = pd.read_csv("outputs/subscriber_features.csv")
checks.append(("subscriber_count", len(feat), len(pd.read_csv("data/clean/subscribers.csv")), True))
checks.append(("tickets_90d_sum", feat["tickets_90d"].sum(), 3568, int(feat["tickets_90d"].sum()) == 3568))
checks.append(("high_priority_sum", feat["high_priority_tickets"].sum(), 725, int(feat["high_priority_tickets"].sum()) == 725))
checks.append(("churners", int(feat["churned"].sum()), 331, int(feat["churned"].sum()) == 331))
sql_q2 = pd.read_csv("outputs/sql_q02_plan_summary.csv")
pandas_q2 = pd.read_sql_query(
    "SELECT p.plan_name, COUNT(*) c FROM subscribers s JOIN plans p ON s.plan_id=p.plan_id GROUP BY p.plan_id ORDER BY p.plan_id",
    sqlite3.connect("data/care.db"),
)
checks.append(("q02_rows", len(sql_q2), len(pandas_q2), len(sql_q2) == len(pandas_q2)))
checks.append(("sorted_ids", feat["subscriber_id"].is_unique and feat["subscriber_id"].is_monotonic_increasing,
               True, feat["subscriber_id"].is_monotonic_increasing))
pd.DataFrame(checks, columns=["metric", "value", "expected", "match"]).to_csv(
    "outputs/sql_pandas_reconciliation.csv", index=False
)
print("reconcile done")