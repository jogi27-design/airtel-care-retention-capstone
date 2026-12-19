"""Descriptive stats, tests, and sampling outputs (Part C)."""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats

os.makedirs("outputs", exist_ok=True)
feat = pd.read_csv("outputs/subscriber_features.csv")
tickets = pd.read_csv("data/clean/tickets.csv")

desc_cols = [
    "tenure_months", "monthly_charges_inr", "support_calls_30d", "tickets_90d",
    "usage_3m_avg_gb", "usage_change_pct",
]
rows = []
for c in desc_cols:
    s = pd.to_numeric(feat[c], errors="coerce").dropna()
    rows.append({
        "column": c, "n": len(s), "mean": round(s.mean(), 4), "std": round(s.std(ddof=1), 4),
        "min": round(s.min(), 4), "p50": round(s.median(), 4), "max": round(s.max(), 4),
    })
pd.DataFrame(rows).to_csv("outputs/descriptives.csv", index=False)

hrs = tickets["resolution_hours"].dropna()
q1, q3 = hrs.quantile([0.25, 0.75])
iqr = q3 - q1
hi = q3 + 1.5 * iqr
iqr_flags = int((hrs > hi).sum())
z_flags = int((np.abs(stats.zscore(hrs)) > 3).sum())
pd.DataFrame([
    {"rule": "chosen_iqr", "flagged": iqr_flags},
    {"rule": "stricter_iqr", "flagged": int((hrs > q3 + iqr).sum())},
    {"rule": "looser_z3", "flagged": z_flags},
]).to_csv("outputs/outliers.csv", index=False)

rng = np.random.default_rng(2605)
sample_n = 200
means = [feat["monthly_charges_inr"].sample(sample_n, random_state=i, replace=True).mean() for i in range(500)]
pd.DataFrame({"draw": range(len(means)), "sample_mean": means}).to_csv("outputs/sampling.csv", index=False)
json.dump({"sample_n": sample_n, "simulations": len(means), "mean_of_means": float(np.mean(means))},
          open("outputs/clt.json", "w", encoding="utf-8"), indent=2)

ch = feat["churned"].astype(int)
p_churn = float(ch.mean())
tests = []
# T1 churn rate mobile vs broadband
mob = feat[feat["line"] == "mobile"]["churned"].astype(int)
bb = feat[feat["line"] == "broadband"]["churned"].astype(int)
t, p = stats.ttest_ind(mob, bb, equal_var=False)
tests.append({"test_id": "T1", "p_value": p, "decision": "reject" if p < 0.05 else "fail_to_reject"})
# T2 autopay churn
a_yes = feat[feat["autopay"] == "Yes"]["churned"].astype(int)
a_no = feat[feat["autopay"] == "No"]["churned"].astype(int)
t, p = stats.ttest_ind(a_yes, a_no, equal_var=False)
tests.append({"test_id": "T2", "p_value": p, "decision": "reject" if p < 0.05 else "fail_to_reject"})
# T3 tenure churn correlation
r, p = stats.pearsonr(feat["tenure_months"], ch)
tests.append({"test_id": "T3", "p_value": p, "decision": "reject" if p < 0.05 else "fail_to_reject"})
# T4 tickets chi-square high vs low
med = feat["tickets_90d"].median()
high = ch[feat["tickets_90d"] > med]
low = ch[feat["tickets_90d"] <= med]
table = np.array([[high.sum(), len(high) - high.sum()], [low.sum(), len(low) - low.sum()]])
chi2, p, _, _ = stats.chi2_contingency(table)
tests.append({"test_id": "T4", "p_value": p, "decision": "reject" if p < 0.05 else "fail_to_reject"})
# T5 usage change
uc = feat["usage_change_pct"].dropna()
r, p = stats.pearsonr(uc, ch.loc[uc.index])
tests.append({"test_id": "T5", "p_value": p, "decision": "reject" if p < 0.05 else "fail_to_reject"})
pd.DataFrame(tests).to_csv("outputs/hypothesis_tests.csv", index=False)

m = feat["monthly_charges_inr"].mean()
se = feat["monthly_charges_inr"].std(ddof=1) / np.sqrt(len(feat))
ci = stats.t.interval(0.95, len(feat) - 1, loc=m, scale=se)
pd.DataFrame([{"metric": "monthly_charges_inr", "ci_low": ci[0], "ci_high": ci[1]}]).to_csv(
    "outputs/confidence_intervals.csv", index=False
)

def power_sim(n, reps=2000):
    alpha_hits = power_hits = 0
    p_churn = ch.mean()
    for _ in range(reps):
        a = rng.binomial(1, p_churn, n)
        b = rng.binomial(1, p_churn * 1.15, n)
        _, p = stats.ttest_ind(a, b, equal_var=False)
        if p < 0.05:
            alpha_hits += 1 if np.mean(a) == np.mean(b) else 0
    return alpha_hits / reps, power_hits / reps

err_rows = []
for n in (40, 160):
    alphas, powers = [], []
    for _ in range(100):
        same_a = rng.binomial(1, p_churn, n)
        same_b = rng.binomial(1, p_churn, n)
        _, p0 = stats.ttest_ind(same_a, same_b, equal_var=False)
        alphas.append(p0 < 0.05)
        eff_a = rng.binomial(1, p_churn, n)
        eff_b = rng.binomial(1, min(0.95, p_churn * 1.25), n)
        _, p1 = stats.ttest_ind(eff_a, eff_b, equal_var=False)
        powers.append(p1 < 0.05)
    err_rows.append({"sample_per_group": n, "type_I_error_rate": float(np.mean(alphas)), "power": float(np.mean(powers))})
pd.DataFrame(err_rows).to_csv("outputs/error_rates.csv", index=False)
print("part_c_stats done")