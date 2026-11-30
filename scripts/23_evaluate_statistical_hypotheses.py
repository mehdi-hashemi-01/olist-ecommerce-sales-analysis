import numpy as np
import pandas as pd
from scipy import stats

from analysis_utils import load_orders, delivered_orders, add_delivery_metrics, load_reviews, write_table
from charts import chart, save
from paths import PROCESSED, TABLES

STAGE = "23_evaluate_statistical_hypotheses"
ALPHA = 0.05
MIN_STATE_ORDERS = 30

print("23 | Statistical hypotheses")
orders = add_delivery_metrics(delivered_orders(load_orders()))
orders = orders.merge(load_reviews(), on="order_id", how="left", validate="one_to_one")
results = []

def record(name, null, test, n, statistic, p_value, effect_name, effect,
           detail, ci_low=np.nan, ci_high=np.nan, ci_name="Not estimated"):
    results.append({
        "hypothesis": name, "null_hypothesis": null, "test": test, "sample_size": n,
        "statistic": statistic, "p_value": p_value, "effect_measure": effect_name,
        "effect_size": effect, "ci_measure": ci_name, "ci_95_low": ci_low, "ci_95_high": ci_high,
        "business_interpretation_note": detail
    })

# 1 | Mann–Whitney: compare ordinal review distributions, late vs on/before promise.
reviewed = orders.dropna(subset=["review_score", "delay_days"]).copy()
late = reviewed.loc[reviewed.delay_days.gt(0), "review_score"]
on_time = reviewed.loc[reviewed.delay_days.le(0), "review_score"]
if len(late) and len(on_time):
    result = stats.mannwhitneyu(late, on_time, alternative="two-sided", method="asymptotic")
    # Positive rank-biserial: higher scores in late group; negative: lower.
    effect = 2 * result.statistic / (len(late) * len(on_time)) - 1
    record("Review scores vs lateness", "Late and on-time score distributions are equal",
           "Mann–Whitney U", len(reviewed), result.statistic, result.pvalue,
           "Rank-biserial correlation (late minus on-time)", effect,
           f"Late n={len(late)}, median={late.median():.2f}; on-time n={len(on_time)}, median={on_time.median():.2f}.")
else:
    record("Review scores vs lateness", "Late and on-time score distributions are equal",
           "Mann–Whitney U", len(reviewed), np.nan, np.nan, "Rank-biserial correlation", np.nan,
           "Not tested: one delivery group is empty.")

# 2 | Chi-square: late status vs negative review (score <= 2).
table = pd.crosstab(reviewed.delay_days.gt(0), reviewed.review_score.le(2)).reindex(
    index=[False, True], columns=[False, True], fill_value=0
)
table.index = ["On or before promise", "Late"]
table.columns = ["Score 3–5", "Score 1–2"]
write_table(table, "23_lateness_review_contingency.csv", index=True)
n = int(table.to_numpy().sum())
if n and table.sum(axis=0).gt(0).all() and table.sum(axis=1).gt(0).all():
    chi2, p, _, expected = stats.chi2_contingency(table, correction=False)
    effect = np.sqrt(chi2 / n)  # 2x2 Cramer's V
    # Large-sample confidence interval for the negative-review risk difference.
    rates = table.iloc[:, 1] / table.sum(axis=1)
    diff = rates.iloc[1] - rates.iloc[0]
    se = np.sqrt((rates * (1-rates) / table.sum(axis=1)).sum())
    ci_low, ci_high = 100 * (diff - 1.96 * se), 100 * (diff + 1.96 * se)
    if expected.min() >= 5:
        record("Negative reviews vs lateness", "Delivery status and negative review are independent",
               "Chi-square", n, chi2, p, "Cramer's V", effect,
               f"Negative reviews: late {100*rates.iloc[1]:.2f}%, on-time {100*rates.iloc[0]:.2f}%.",
               ci_low, ci_high, "Negative-review risk difference (percentage points)")
    else:
        odds, p_fisher = stats.fisher_exact(table.to_numpy())
        record("Negative reviews vs lateness", "Delivery status and negative review are independent",
               "Fisher exact (small expected cell)", n, odds, p_fisher, "Cramer's V (descriptive)", effect,
               "Small expected count; normal-approximation confidence interval not reported.")
else:
    record("Negative reviews vs lateness", "Delivery status and negative review are independent",
           "Chi-square", n, np.nan, np.nan, "Cramer's V", np.nan, "Not tested: absent contingency margin.")

# 3 | Spearman: order-level maximum mapped shipping distance vs delivery days.
# Run step 22 first. Each order contributes at most one observation.
distance = pd.read_csv(PROCESSED / "22_order_distances.csv")
orders = orders.merge(distance[["order_id", "max_distance_km"]], on="order_id",
                      how="left", validate="one_to_one")

def spearman_test(name, x, y, interpretation):
    data = orders[[x, y]].dropna()
    if len(data) >= 3 and data[x].nunique() > 1 and data[y].nunique() > 1:
        result = stats.spearmanr(data[x], data[y])
        record(name, "No monotonic association", "Spearman correlation", len(data),
               result.statistic, result.pvalue, "Spearman rho", result.statistic, interpretation)
    else:
        record(name, "No monotonic association", "Spearman correlation", len(data),
               np.nan, np.nan, "Spearman rho", np.nan, "Not tested: insufficient variation or records.")

spearman_test("Shipping distance vs delivery time", "max_distance_km", "delivery_days",
              "Approximate maximum straight-line distance per fully mapped order; not a causal effect.")

# 4 | Kruskal–Wallis: states with sufficient valid delivery observations.
valid = orders.dropna(subset=["delivery_days", "customer_state"])
groups = [group.delivery_days.to_numpy() for _, group in valid.groupby("customer_state")
          if len(group) >= MIN_STATE_ORDERS]
k = len(groups)
n = sum(len(group) for group in groups)
if k >= 2 and n > k and np.unique(np.concatenate(groups)).size > 1:
    result = stats.kruskal(*groups)
    epsilon = max(0, (result.statistic - k + 1)/(n-k))
    record("Delivery duration across states", "Eligible state delivery-time distributions are equal",
           "Kruskal–Wallis", n, result.statistic, result.pvalue, "Rank-based epsilon squared", epsilon,
           f"{k} states with at least {MIN_STATE_ORDERS} valid orders; omnibus test, not pairwise comparisons.")
else:
    record("Delivery duration across states", "Eligible state delivery-time distributions are equal",
           "Kruskal–Wallis", n, np.nan, np.nan, "Rank-based epsilon squared", np.nan,
           "Not tested: insufficient groups or variation.")

# 5 | Spearman: order freight vs merchandise value.
spearman_test("Freight vs merchandise value", "freight_value", "items_value",
              "Order-level association; basket size, distance and product characteristics may confound it.")

report = pd.DataFrame(results)
# Holm adjustment across successfully evaluated hypotheses (family-wise error).
report["p_value_holm"] = np.nan
valid_p = report.p_value.dropna().sort_values()
m = len(valid_p)
if m:
    adjusted = np.minimum(1, np.maximum.accumulate(valid_p.to_numpy() * np.arange(m, 0, -1)))
    report.loc[valid_p.index, "p_value_holm"] = adjusted
report["decision"] = np.select(
    [report.p_value_holm.isna(), report.p_value_holm.lt(ALPHA)],
    ["Not tested", "Reject null"], default="Do not reject null"
)
# Preserve small p-values rather than rounding them to zero in CSV output.
report.to_csv(TABLES / "23_hypothesis_test_results.csv", index=False, float_format="%.10g")
write_table(pd.DataFrame([{"alpha": ALPHA, "multiple_testing": "Holm", "tests_evaluated": m,
                            "analysis_grain": "one row per order", "review_policy": "latest valid review per order",
                            "limitation": "Exploratory; repeated buyers or sellers may violate independence."}]),
            "23_statistical_settings.csv")

fig, ax = chart("Statistical evidence across hypotheses", "Holm-adjusted p-values | Dashed line = alpha 0.05 | Not business impact", height=5.5)
fig.subplots_adjust(left=.39)
tested = report.dropna(subset=["p_value_holm"])
if not tested.empty:
    # Cap the chart at 20 to keep very small p-values readable; exact values remain in CSV.
    evidence = -np.log10(tested.p_value_holm.clip(lower=1e-20))
    bars = ax.barh(tested.hypothesis, evidence,
                   color=np.where(tested.p_value_holm.lt(ALPHA), "#317E83", "#AEBBC1"))
    ax.axvline(-np.log10(ALPHA), color="#C56B40", linestyle="--", label="Adjusted p = 0.05")
    ax.invert_yaxis()
else:
    ax.text(.5, .5, "No hypotheses could be evaluated", transform=ax.transAxes, ha="center")
ax.set_xlabel("−log10(adjusted p-value), capped at 20")
save(fig, STAGE, "hypothesis_test_evidence.png")
print(report[["hypothesis", "sample_size", "p_value_holm", "effect_measure", "effect_size", "decision"]].to_string(index=False))
print("These observational tests do not establish causal effects. Review impact and sample sizes alongside p-values.")
