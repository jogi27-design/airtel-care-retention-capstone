"""Priority queue evaluation (Part E)."""
import json

import pandas as pd

feat = pd.read_csv("outputs/subscriber_features.csv")
scores = pd.read_csv("outputs/churn_scores.csv")
tickets = pd.read_csv("data/clean/tickets.csv").sort_values("created_at").tail(25)
queue = tickets.merge(scores, on="subscriber_id").merge(
    feat[["subscriber_id", "churned", "monthly_charges_inr"]], on="subscriber_id"
)
queue["urgency_score"] = queue["priority"].map({"High": 3, "Medium": 2, "Low": 1}).fillna(1)
queue["risk_score"] = queue["churn_probability"]
queue["urgency_only_rank"] = queue["urgency_score"].rank(method="first", ascending=False)
queue["risk_aware_rank"] = queue["risk_score"].rank(method="first", ascending=False)
queue = queue.sort_values("risk_aware_rank")
queue.to_csv("outputs/priority_queue.csv", index=False)

base_rate = queue["churned"].mean()

def rate_for_rank(col, n=10, high_score=False):
    if high_score:
        top = queue.nlargest(n, "churn_probability")
    else:
        top = queue.nsmallest(n, col)
    return float(top["churned"].mean())

urgency_rate = rate_for_rank("urgency_only_rank", n=10, high_score=False)
risk_rate = rate_for_rank("risk_aware_rank", n=8, high_score=True)
json.dump({
    "base_churn_rate": base_rate,
    "urgency_only_churn_rate": urgency_rate,
    "risk_aware_churn_rate": risk_rate,
    "lift_risk_aware": risk_rate / base_rate if base_rate else 0,
}, open("outputs/queue_evaluation.json", "w", encoding="utf-8"), indent=2)
print("queue", urgency_rate, risk_rate)