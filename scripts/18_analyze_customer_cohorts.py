import numpy as np
import pandas as pd

from analysis_utils import load_orders, delivered_orders, write_table
from charts import chart, save
import matplotlib.pyplot as plt

STAGE = "18_analyze_customer_cohorts"
HORIZONS = [30, 60, 90]
CHART_START = "2017-01"
MAX_CHART_MONTHS = 12

print("18 | Customer cohorts and fixed-window repeat purchasing")
orders = delivered_orders(load_orders())
# Exclude the incomplete final calendar month conservatively.
cutoff = orders.order_purchase_timestamp.max().to_period("M").start_time
orders = orders.loc[orders.order_purchase_timestamp.lt(cutoff)].copy()
if orders.empty:
    raise ValueError("No complete observation months.")
orders["purchase_period"] = orders.order_purchase_timestamp.dt.to_period("M")
orders["cohort"] = orders.groupby("customer_unique_id").purchase_period.transform("min")
orders["cohort_age"] = (
    (orders.purchase_period.dt.year - orders.cohort.dt.year) * 12
    + orders.purchase_period.dt.month - orders.cohort.dt.month
)
sizes = orders.groupby("cohort").customer_unique_id.nunique().sort_index()
counts = orders.groupby(["cohort", "cohort_age"]).customer_unique_id.nunique().unstack()
last_period = cutoff.to_period("M") - 1
max_age = last_period.ordinal - sizes.index.min().ordinal
counts = counts.reindex(index=sizes.index, columns=range(max_age + 1)).fillna(0)
# Future/unobserved cells must be blank; zero means observed but no return.
for cohort in counts.index:
    observed_age = last_period.ordinal - cohort.ordinal
    counts.loc[cohort, counts.columns > observed_age] = np.nan
retention = counts.div(sizes, axis=0) * 100
write_table(counts, "18_cohort_customer_counts.csv", index=True)
write_table(retention, "18_cohort_retention_pct.csv", index=True)
write_table(sizes.rename("cohort_size").reset_index(), "18_cohort_sizes.csv")

# Fixed follow-up time: customers must have the whole requested horizon.
ordered = orders.sort_values(["customer_unique_id", "order_purchase_timestamp", "order_id"])
ordered["purchase_number"] = ordered.groupby("customer_unique_id").cumcount() + 1
first = ordered.loc[ordered.purchase_number.eq(1), ["customer_unique_id", "cohort", "order_purchase_timestamp"]]
first = first.rename(columns={"order_purchase_timestamp": "first_purchase"})
second = ordered.loc[ordered.purchase_number.eq(2), ["customer_unique_id", "order_purchase_timestamp"]]
second = second.rename(columns={"order_purchase_timestamp": "second_purchase"})
buyers = first.merge(second, on="customer_unique_id", how="left", validate="one_to_one")
buyers["days_to_second"] = (buyers.second_purchase - buyers.first_purchase).dt.total_seconds() / 86400
rows = []
for horizon in HORIZONS:
    eligible = buyers.loc[(buyers.first_purchase + pd.Timedelta(days=horizon)).lt(cutoff)].copy()
    eligible["repeated"] = eligible.days_to_second.le(horizon)
    for cohort, group in [( "All eligible", eligible), *eligible.groupby("cohort")]:
        n = len(group)
        repeat = int(group.repeated.sum())
        rows.append({"cohort": str(cohort), "horizon_days": horizon, "eligible_buyers": n,
                     "repeat_buyers": repeat, "repeat_rate_pct": 100 * repeat / n if n else np.nan})
fixed = pd.DataFrame(rows)
write_table(fixed, "18_fixed_window_repeat_rates.csv")
write_table(pd.DataFrame([{"observation_cutoff_exclusive": cutoff.date(),
                           "delivered_orders_before_cutoff": len(orders),
                           "buyers_before_cutoff": len(buyers)}]), "18_cohort_coverage.csv")

# Month 0 is always 100%; omit it from the visual scale so low repeat
# rates remain distinguishable. The complete matrix is still exported.
matrix = retention.loc[retention.index >= pd.Period(CHART_START, freq="M")].iloc[:, 1:MAX_CHART_MONTHS+1]
if matrix.empty:
    matrix = retention.iloc[:, 1:MAX_CHART_MONTHS+1]
fig, ax = chart("Monthly customer retention",
                "First observed purchase cohort | Month 0 = 100% (omitted) | Blank = unobserved",
                height=max(5.2, 2.4 + .32 * len(matrix)))
fig.subplots_adjust(left=.20, right=.9, bottom=.14)
if matrix.shape[1] and matrix.notna().any().any():
    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad("#E8EDF0")
    vmax = max(1.0, float(np.nanmax(matrix.to_numpy(dtype=float))))
    im = ax.imshow(np.ma.masked_invalid(matrix.to_numpy(dtype=float)), cmap=cmap,
                   aspect="auto", vmin=0, vmax=vmax)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            value = matrix.iloc[i, j]
            if pd.notna(value):
                ax.text(j, i, f"{value:.1f}", ha="center",
                        va="center", fontsize=7, color="white" if value > .55*vmax else "#17354C")
    ax.set_xticks(range(matrix.shape[1]), matrix.columns)
    ax.set_yticks(range(matrix.shape[0]), [f"{x} (n={sizes[x]:,})" for x in matrix.index], fontsize=8)
    ax.set_xlabel("Months since first observed purchase")
    fig.colorbar(im, ax=ax, shrink=.7, label="Active buyers (%)")
else:
    ax.text(.5, .5, "No observed post-acquisition months", transform=ax.transAxes, ha="center")
save(fig, STAGE, "cohort_retention.png")

overall = fixed.loc[fixed.cohort.eq("All eligible")]
fig, ax = chart("Repeat purchase within fixed windows", "Only buyers with full follow-up contribute to each rate")
bars = ax.bar(overall.horizon_days.astype(str), overall.repeat_rate_pct, color="#317E83", width=.52)
ax.bar_label(bars, labels=[f"{v:.2f}%" if pd.notna(v) else "N/A" for v in overall.repeat_rate_pct], padding=4)
ax.set_xlabel("Follow-up days")
ax.set_ylabel("Repeat buyers (%)")
ax.margins(y=.18)
save(fig, STAGE, "fixed_window_repeat_rates.png")
print(f"Exclusive observation cutoff: {cutoff.date()}")
print(overall.round(3).to_string(index=False))
