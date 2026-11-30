import numpy as np
import pandas as pd

from analysis_utils import (load_orders, delivered_orders, add_delivery_metrics, load_items,
                            delivery_summary, write_table, horizontal_bars)
from charts import chart, save
from paths import RAW

STAGE = "21_analyze_logistics_performance"
MIN_EVALUATED = 30

print("21 | Logistics and fulfillment")
orders = add_delivery_metrics(delivered_orders(load_orders()))
stages = [
    ("approval_days", "order_purchase_timestamp", "order_approved_at"),
    ("processing_days", "order_approved_at", "order_delivered_carrier_date"),
    ("transit_days", "order_delivered_carrier_date", "order_delivered_customer_date"),
]
quality = []
for name, start, end in stages:
    duration = (orders[end] - orders[start]).dt.total_seconds() / 86400
    quality.append({"stage": name, "missing_intervals": int(duration.isna().sum()),
                    "negative_intervals": int(duration.lt(0).sum()),
                    "valid_intervals": int(duration.ge(0).sum())})
    orders[name] = duration.where(duration.ge(0))
names = [stage[0] for stage in stages]
# Compare stage durations on a common population with all milestones valid.
complete = orders.dropna(subset=names + ["delivery_days"]).copy()
if not complete.empty and not np.allclose(complete[names].sum(axis=1), complete.delivery_days, atol=1e-6):
    raise ValueError("Fulfillment intervals do not reconcile to total delivery duration.")
stage_summary = pd.DataFrame({
    "stage": names,
    "complete_orders": len(complete),
    "median_days": [complete[name].median() for name in names],
    "mean_days": [complete[name].mean() for name in names],
    "p90_days": [complete[name].quantile(.90) for name in names],
})
write_table(pd.DataFrame(quality), "21_milestone_quality.csv")
write_table(stage_summary, "21_fulfillment_stage_stats.csv")
states = delivery_summary(orders, "customer_state").sort_values("late_orders", ascending=False)
monthly = delivery_summary(orders, "purchase_month").sort_values("purchase_month")
write_table(states, "21_delivery_by_state.csv")
write_table(monthly, "21_delivery_by_month.csv")

# Unique route/order pairs; routes are state pairs, not physical carrier paths.
sellers = pd.read_csv(RAW / "olist_sellers_dataset.csv", usecols=["seller_id", "seller_state"])
items = load_items().merge(orders[["order_id", "customer_state"]], on="order_id", validate="many_to_one")
routes = items.merge(sellers, on="seller_id", how="left", validate="many_to_one")
routes = routes[["order_id", "seller_state", "customer_state"]].drop_duplicates()
routes = routes.merge(orders[["order_id", "delivery_days", "delay_days", "late_delay_days"]],
                      on="order_id", validate="many_to_one")
routes["route"] = routes.seller_state.fillna("Unknown") + " → " + routes.customer_state.fillna("Unknown")
route_summary = delivery_summary(routes, "route").sort_values("late_orders", ascending=False)
write_table(route_summary, "21_delivery_by_route.csv")

labels = ["Approval", "Processing", "Transit"]
fig, ax = chart("Where is delivery time spent?", f"Identical sample of {len(complete):,} complete valid delivered orders")
if not complete.empty:
    bars = ax.bar(labels, stage_summary.median_days, color=["#A8D0CE", "#317E83", "#244B65"], width=.65)
    ax.bar_label(bars, labels=[f"{v:.2f} d" for v in stage_summary.median_days], padding=4)
    ax.margins(y=.15)
else:
    ax.text(.5, .5, "No complete valid intervals", ha="center", transform=ax.transAxes)
ax.set_ylabel("Median elapsed days")
save(fig, STAGE, "fulfillment_stage_duration.png")
top = states.loc[states.evaluated_deliveries.ge(MIN_EVALUATED)].nlargest(10, "late_orders")
horizontal_bars(top.customer_state, top.late_orders, "States with the most late orders",
                f"At least {MIN_EVALUATED} evaluable orders | Ranked by late count",
                STAGE, "late_orders_by_state.png", "Late orders")
eligible_routes = route_summary.loc[route_summary.evaluated_deliveries.ge(MIN_EVALUATED)].nlargest(10, "late_orders")
horizontal_bars(eligible_routes.route, eligible_routes.late_rate_pct, "Late-delivery rates on major problem routes",
                f"Top late counts | At least {MIN_EVALUATED} evaluable route-order pairs",
                STAGE, "late_rates_by_route.png", "Late deliveries (%)")
print(f"Orders with complete, valid milestone intervals: {len(complete):,}/{len(orders):,}")
print(stage_summary.round(2).to_string(index=False))
print("Shared orders can appear in more than one route; do not sum route-level order counts.")
