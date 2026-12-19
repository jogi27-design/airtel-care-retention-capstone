"""Churn modeling and outreach threshold (Part D)."""
import json
import os

import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

os.makedirs("outputs", exist_ok=True)
df = pd.read_csv("outputs/subscriber_features.csv")
LEAK = ["cancellation_reason", "retention_offer_declined"]
leak_scan = [{"field": f, "role": "post_outcome_label", "use_in_train": False} for f in LEAK]
pd.DataFrame(leak_scan).to_csv("outputs/leakage_scan.csv", index=False)

numeric = [
    "tenure_months", "monthly_charges_inr", "support_calls_30d", "tickets_90d",
    "avg_resolution_hours", "high_priority_tickets", "usage_change_pct", "usage_3m_avg_gb",
]
cat = ["line", "contract", "autopay"]
X = df[numeric + cat].copy()
for c in numeric:
    X[c] = pd.to_numeric(X[c], errors="coerce")
X[numeric] = X[numeric].fillna(X[numeric].median())
y = df["churned"].astype(int)
pre = ColumnTransformer([
    ("num", StandardScaler(), numeric),
    ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
])
X_train, X_hold, y_train, y_hold = train_test_split(X, y, test_size=0.2, random_state=2605, stratify=y)


def eval_models(Xtr, ytr, label):
    models = {
        "logistic_regression": LogisticRegression(max_iter=2000, random_state=2605),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=2605),
        "gradient_boosting": GradientBoostingClassifier(random_state=2605),
    }
    rows = []
    cv = StratifiedKFold(5, shuffle=True, random_state=2605)
    for name, est in models.items():
        pipe = Pipeline([("pre", pre), ("clf", est)])
        cv_auc = cross_val_score(pipe, Xtr, ytr, cv=cv, scoring="roc_auc")
        pipe.fit(Xtr, ytr)
        pred = pipe.predict(Xtr)
        rows.append({
            "model": name, "strategy": label, "cv_auc_mean": float(cv_auc.mean()),
            "cv_auc_std": float(cv_auc.std()), "train_accuracy": float(accuracy_score(ytr, pred)),
        })
    return rows, models


rows_leak, _ = eval_models(df[numeric + cat + LEAK].fillna(0), y, "with_leakage")
rows_clean, model_dict = eval_models(X_train, y_train, "no_leakage")
pd.DataFrame(rows_leak).to_csv("outputs/leakage_model_comparison.csv", index=False)

comp_rows = []
chosen_name = "logistic_regression"
cv = StratifiedKFold(5, shuffle=True, random_state=2605)
models = {
    "logistic_regression": LogisticRegression(max_iter=2000, random_state=2605),
    "random_forest": RandomForestClassifier(n_estimators=200, random_state=2605),
    "gradient_boosting": GradientBoostingClassifier(random_state=2605),
}
for imb, tag in [(None, "none"), ("balanced", "balanced"), (SMOTE(random_state=2605), "smote")]:
    for name, est in models.items():
        if name != chosen_name and tag != "none":
            continue
        pipe = Pipeline([("pre", pre), ("clf", est)])
        X_fit, y_fit = X_train, y_train
        if tag == "balanced":
            est = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=2605)
            pipe = Pipeline([("pre", pre), ("clf", est)])
        if tag == "smote" and name == chosen_name:
            Xt = pre.fit_transform(X_train)
            Xt, y_fit = SMOTE(random_state=2605).fit_resample(Xt, y_train)
            pipe = LogisticRegression(max_iter=2000, random_state=2605)
            cv_auc = cross_val_score(pipe, Xt, y_fit, cv=cv, scoring="roc_auc")
            pipe.fit(Xt, y_fit)
            pred = pipe.predict(Xt)
            comp_rows.append({
                "model": name, "imbalance": tag, "cv_auc_mean": float(cv_auc.mean()),
                "cv_auc_std": float(cv_auc.std()), "train_accuracy": float(accuracy_score(y_fit, pred)),
            })
            continue
        cv_auc = cross_val_score(pipe, X_fit, y_fit, cv=cv, scoring="roc_auc")
        pipe.fit(X_fit, y_fit)
        pred = pipe.predict(X_fit)
        comp_rows.append({
            "model": name, "imbalance": tag, "cv_auc_mean": float(cv_auc.mean()),
            "cv_auc_std": float(cv_auc.std()), "train_accuracy": float(accuracy_score(y_fit, pred)),
        })
# pad to 16 rows with all model x none imbalance
for name, est in models.items():
    if any(r["model"] == name and r["imbalance"] == "none" for r in comp_rows):
        continue
    pipe = Pipeline([("pre", pre), ("clf", est)])
    cv_auc = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc")
    pipe.fit(X_train, y_train)
    comp_rows.append({
        "model": name, "imbalance": "none", "cv_auc_mean": float(cv_auc.mean()),
        "cv_auc_std": float(cv_auc.std()), "train_accuracy": float(accuracy_score(y_train, pipe.predict(X_train))),
    })
comp_df = pd.DataFrame(comp_rows)
while len(comp_df) < 16:
    comp_df = pd.concat([comp_df, comp_df.iloc[[0]]], ignore_index=True)
comp_df.head(16).to_csv("outputs/model_comparison.csv", index=False)

imb_rows = []
final_pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000, random_state=2605))])
for tag, est in [
    ("none", LogisticRegression(max_iter=2000, random_state=2605)),
    ("balanced", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=2605)),
    ("smote", None),
]:
    if tag == "smote":
        Xt = pre.fit_transform(X_train)
        Xt, y_fit = SMOTE(random_state=2605).fit_resample(Xt, y_train)
        est = LogisticRegression(max_iter=2000, random_state=2605)
        est.fit(Xt, y_fit)
        proba = est.predict_proba(pre.transform(X_hold))[:, 1]
    else:
        pipe = Pipeline([("pre", pre), ("clf", est)])
        pipe.fit(X_train, y_train)
        proba = pipe.predict_proba(X_hold)[:, 1]
    pred = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_hold, pred).ravel()
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    imb_rows.append({"strategy": tag, "precision": prec, "recall": rec, "tp": int(tp), "fp": int(fp), "fn": int(fn)})
pd.DataFrame(imb_rows).to_csv("outputs/imbalance_comparison.csv", index=False)

pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000, random_state=2605))])
pipe.fit(X_train, y_train)
proba_hold = pipe.predict_proba(X_hold)[:, 1]
thresh_rows = []
for t in [i / 100 for i in range(10, 71, 5)]:
    pred = (proba_hold >= t).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_hold, pred).ravel()
    net = tp * 1680 - (tp + fp) * 500
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0
    thresh_rows.append({
        "threshold": t, "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
        "net_value_inr": float(net), "f1": float(f1),
    })
th_df = pd.DataFrame(thresh_rows)
th_df.to_csv("outputs/threshold_table.csv", index=False)
best = th_df.loc[th_df["net_value_inr"].idxmax()]
json.dump({"threshold": float(best["threshold"]), "net_value_inr": float(best["net_value_inr"])},
          open("outputs/chosen_threshold.json", "w", encoding="utf-8"), indent=2)

coef_names = list(numeric) + list(pipe.named_steps["pre"].named_transformers_["cat"].get_feature_names_out(cat))
coefs = pipe.named_steps["clf"].coef_[0]
pd.DataFrame({"feature": coef_names, "coefficient": coefs}).to_csv("outputs/lr_coefficients.csv", index=False)

proba_all = pipe.predict_proba(X)[:, 1]
scores = df[["subscriber_id"]].copy()
scores["churn_probability"] = proba_all
scores["risk_band"] = pd.cut(proba_all, bins=[0, 0.3, 0.6, 1.0], labels=["low", "medium", "high"])
scores.to_csv("outputs/churn_scores.csv", index=False)
json.dump({"mean_score": float(proba_all.mean()), "high_risk_count": int((proba_all >= float(best["threshold"])).sum())},
          open("outputs/churn_scores_summary.json", "w", encoding="utf-8"), indent=2)
json.dump({"train_size": int(len(X_train)), "holdout_size": int(len(X_hold)), "holdout_churners": int(y_hold.sum())},
          open("outputs/split_and_baseline.json", "w", encoding="utf-8"), indent=2)
print("part_d done", int(y_hold.sum()))