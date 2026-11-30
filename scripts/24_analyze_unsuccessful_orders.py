import numpy as np
import pandas as pd

from analysis_utils import load_orders, load_items, add_categories, write_table, horizontal_bars
from charts import chart, save

STAGE = "24_analyze_unsuccessful_orders"
MIN_ORDERS = 100

print("24 | Unsuccessful orders and order status")
orders = load_orders()
orders["canceled"] = orders.order_status.eq("canceled")
orders["unavailable"] = orders.order_status.eq("unavailable")
orders["failed"] = orders.canceled | orders.unavailable
orders["delivered"] = orders.order_status.eq("delivered")
status = orders.groupby("order_status", dropna=False).agg(
    orders=("order_id", "size"), orders_with_item_value=("items_value", "count"),
    recorded_merchandise_value_brl=("items_value", lambda x: x.sum(min_count=1))
).reset_index().sort_values("orders", ascending=False)
status["share_pct"] = 100 * status.orders / len(orders)
write_table(status, "24_order_status_summary.csv")

def failure_summary(frame, key):
    summary = frame.groupby(key, dropna=False).agg(
        orders=("order_id", "nunique"), canceled_orders=("canceled", "sum"),
        unavailable_orders=("unavailable", "sum"), failed_orders=("failed", "sum"),
        delivered_orders=("delivered", "sum")
    ).reset_index()
    summary["cancellation_rate_pct"] = 100 * summary.canceled_orders / summary.orders
    summary["unavailable_rate_pct"] = 100 * summary.unavailable_orders / summary.orders
    summary["failed_rate_pct"] = 100 * summary.failed_orders / summary.orders
    return summary

monthly = failure_summary(orders, "purchase_month").sort_values("purchase_month")
states = failure_summary(orders, "customer_state").sort_values("failed_orders", ascending=False)
write_table(monthly, "24_failures_by_month.csv")
write_table(states, "24_failures_by_state.csv")

items = add_categories(load_items())
links = items[["category", "order_id"]].drop_duplicates()
# Keep orders without item records as a separate unknown group.
without_items = orders.loc[~orders.order_id.isin(links.order_id), ["order_id"]].copy()
without_items["category"] = "no_item_record"
links = pd.concat([links, without_items], ignore_index=True).merge(
    orders[["order_id", "canceled", "unavailable", "failed", "delivered"]],
    on="order_id", how="inner", validate="many_to_one"
)
categories = failure_summary(links, "category").sort_values("failed_orders", ascending=False)
write_table(categories, "24_failures_by_category.csv")
failed = orders.loc[orders.failed].copy()
write_table(pd.DataFrame([{
    "all_orders": len(orders), "delivered_orders": int(orders.delivered.sum()),
    "other_not_delivered_statuses": int((~orders.delivered & ~orders.failed).sum()),
    "canceled_orders": int(orders.canceled.sum()), "unavailable_orders": int(orders.unavailable.sum()),
    "failed_orders": len(failed), "failed_rate_pct": 100 * len(failed) / len(orders),
    "failed_orders_with_item_value": int(failed.items_value.notna().sum()),
    "failed_orders_with_no_item_value": int(failed.items_value.isna().sum()),
    "recorded_failed_merchandise_value_brl": failed.items_value.sum(min_count=1)
}]), "24_unsuccessful_order_kpis.csv")
horizontal_bars(status.order_status.astype(str), status.share_pct, "Order status distribution",
                "All observed orders | Canceled and unavailable are reported separately",
                STAGE, "order_status_distribution.png", "Share of all orders (%)")
top = states.loc[states.orders.ge(MIN_ORDERS)].nlargest(10, "failed_orders")
horizontal_bars(top.customer_state, top.failed_rate_pct, "States with the most failed orders",
                f"Ranked by failure count | At least {MIN_ORDERS} total orders",
                STAGE, "failed_rate_by_state.png", "Canceled or unavailable (%)")
top = categories.loc[(categories.orders.ge(MIN_ORDERS)) &
                     categories.category.ne("no_item_record")].nlargest(10, "failed_orders")
horizontal_bars(top.category.str.replace("_", " ").str.title(), top.failed_rate_pct,
                "Failure rates in major categories", f"Top failure counts | At least {MIN_ORDERS} linked orders",
                STAGE, "failed_rate_by_category.png", "Canceled or unavailable (%)")
fig, ax = chart("Monthly unsuccessful-order rates", f"Purchase months with at least {MIN_ORDERS} orders")
plot = monthly.loc[monthly.orders.ge(MIN_ORDERS)].dropna(subset=["purchase_month"]).copy()
if not plot.empty:
    ax.plot(pd.to_datetime(plot.purchase_month), plot.cancellation_rate_pct, color="#C56B40", marker="o",
            markersize=3, label="Canceled")
    ax.plot(pd.to_datetime(plot.purchase_month), plot.unavailable_rate_pct, color="#317E83", marker="o",
            markersize=3, label="Unavailable")
    fig.autofmt_xdate()
    ax.legend(frameon=False)
else:
    ax.text(.5, .5, "No month meets the minimum order threshold", transform=ax.transAxes, ha="center")
    ax.set_xticks([])
ax.set_ylabel("Share of observed orders (%)")
ax.grid(alpha=.2)
save(fig, STAGE, "monthly_failed_rates.png")
print(status.round(2).to_string(index=False))
print(f"Canceled or unavailable: {len(failed):,}/{len(orders):,} ({100*len(failed)/len(orders):.2f}%)")
print("Other non-delivered statuses may be unresolved; no inference about refunds or returns.")
