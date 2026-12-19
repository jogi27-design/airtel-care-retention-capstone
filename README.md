# Airtel Care and Retention Desk

> Working template. Replace every bracketed note with your own measured results and explanation before committing. Do not copy reference values from the assignment as if they were measured.

## Project overview

[Explain how synthetic subscriber, usage and ticket data move from ingestion to SQL, statistical analysis, churn scoring and the care console. State that the policies and customer data are fictional.]

## How to run

[Record the Python version you actually used. Create a fresh environment and activate it. If offline installation is required, install the pinned packages from a pre-populated local wheel cache. The scripts themselves must not access the network.]

```bash
python -m pip install -r requirements.txt
python generate_data.py
python part_a_clean.py
python build_db.py
python run_queries.py
python part_b_reconcile.py
python part_c_stats.py
pytest -q tests/test_charts.py > outputs/pytest_charts.txt
python part_d_model.py
python part_e_extract.py
python rag.py
python guards.py
pytest -q tests/test_app.py > outputs/pytest_app.txt
python part_e_queue.py
```

[This order assumes `part_a_clean.py` calls `fetch_all` and writes the ingestion report, and `part_b_reconcile.py` copies the q09 result to `subscriber_features.csv`. If your implementation does either in a separate command, insert that command here. Verify both pytest commands exit successfully. Optional local console command: `python -m streamlit run app.py`.]

## Part A: Ingest, validate and clean

### A-1. Audit findings
[Pick three findings from `outputs/audit_report.csv`. For each, explain what it would distort in the churn model. Distinguish stale duplicates from exact duplicates.]

### A-2. Imputation trade-off
[Report all three MAEs from `outputs/imputation_experiment.csv`, calculate the extra INR error per subscriber for each rejected option, and explain when a global fallback might be preferable.]

## Part B: Relational layer

### B-1. Engine and set-operation trade-off
[Report measured q07 and q08 seconds from `outputs/engine_comparison.csv`. Choose an engine for 100 million rows without extrapolating your small-table timings. Explain UNION vs UNION ALL using `outputs/sql_q05_set_operations.csv`.]

### B-2. What the constraints prevented
[Write one line for each of the five failed inserts in `outputs/constraint_tests.csv`: the real mistake and the downstream consequence.]

## Part C: Statistical evidence

### C-1. Hypothesis tests
[For T1 through T5, give H0, H1, why the test fits, and the decision in plain language. Use `outputs/hypothesis_tests.csv`. Do not equate failure to reject with proof of equality.]

### C-2. Sample-size trade-off
[Use `outputs/error_rates.csv` to compare Type I error and power at both sample sizes. State the 120 extra tickets per study and what the extra reviews buy.]

### C-3. Chart messages
[For the city bar chart, resolution histogram and correlation heatmap, name the audience, one computed finding and why the chart type fits. Do not commit rendered images.]

### C-4. Outlier-review trade-off
[Use `outputs/outliers.csv` to choose a review rule. Compare how many tickets the chosen, stricter and looser rules flag.]

## Part D: Churn and outreach

### D-1. Leakage
[Use `outputs/leakage_scan.csv` and `outputs/leakage_model_comparison.csv`. Explain when the two leakage fields become available and propose a point-in-time feature check.]

### D-2. Model trade-off
[Compare the chosen model with two rejected models using mean CV AUC, its two-standard-deviation range, and training versus CV accuracy from `outputs/model_comparison.csv`.]

### D-3. Imbalance trade-off
[Compare none, balanced class weights and SMOTE from `outputs/imbalance_comparison.csv`. Explain the practical cost of the precision and recall change for a call list.]

### D-4. Outreach threshold trade-off
[Use `outputs/threshold_table.csv` and `outputs/chosen_threshold.json` to compare net value at the money-optimal and F1-optimal thresholds. Recompute all 13 rows at INR 1,000 per contact. Note the grid ends at 0.70 and the same holdout selected the threshold.]

### D-5. What the coefficients suggest
[Use two signed values from `outputs/lr_coefficients.csv` to motivate two actions. State what the coefficients do not prove.]

## Part E: Care assistant

### E-1. Extraction retry trade-off
[Use `outputs/extraction_tradeoff.csv` and `outputs/prompt_cleaning.json`. Compare recovered tickets, calls and prompt characters at one, two and three attempts. Describe what happens to tickets that still fail.]

### E-2. Retrieval trade-off
[Use `outputs/retrieval_eval.csv` and `outputs/rag_choice.json`. Compare wrong answers and over-refusals, explain window/k=3 behavior, and state what lexical hashing misses.]

### E-3. Guard coverage and limits
[For empty, length, blocked phrases, repeated characters and the customer-text instruction, explain one thing each stops and one thing it does not. Cite `outputs/guard_results.csv` and `outputs/prompt_ablation.csv`.]

### E-4. Queue trade-off
[Compare distinct-subscriber churn rates and lift from `outputs/queue_evaluation.json`. State who moves down and when service fairness or a strict first-in SLA would favor urgency-only.]

## Trade-off ledger

| Answer | Alternatives compared | Measured numbers and file | Choice | What it costs |
|---|---|---|---|---|
| A-2 | Global mean, global median, plan median | `outputs/imputation_experiment.csv`: [MAEs] | [choice] | [cost] |
| B-1 | SQLite, pandas, DuckDB | `outputs/engine_comparison.csv`: [seconds] | [choice] | [cost] |
| C-2 | 40 vs 160 tickets | `outputs/error_rates.csv`: [error and power] | [choice] | [cost] |
| C-4 | IQR cutoffs vs z-score | `outputs/outliers.csv`: [counts] | [choice] | [cost] |
| D-2 | Chosen model vs two alternatives | `outputs/model_comparison.csv`: [CV and training metrics] | [choice] | [cost] |
| D-3 | None, balanced, SMOTE | `outputs/imbalance_comparison.csv`: [metrics] | [choice] | [cost] |
| D-4 | Net-value vs F1 threshold | `outputs/threshold_table.csv`: [INR values] | [choice] | [cost] |
| E-1 | One, two or three attempts | `outputs/extraction_tradeoff.csv`: [accepts and calls] | [choice] | [cost] |
| E-2 | Article vs window, k and cutoffs | `outputs/retrieval_eval.csv`: [answer outcomes] | [choice] | [cost] |
| E-4 | Urgency-only vs risk-aware | `outputs/queue_evaluation.json`: [rates and lift] | [choice] | [cost] |

## Decision memo

[In at most 250 words, name the model, threshold, max_attempts and retrieval configuration with measured evidence. State three risks, including synthetic data and the language and embedding stand-ins. Consider the risk that same-window signals or threshold selection on the holdout make the offline estimate optimistic.]
