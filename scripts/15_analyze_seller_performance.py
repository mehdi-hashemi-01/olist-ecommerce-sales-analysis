import numpy as np

from analysis_utils import (load_orders, delivered_orders, load_items, add_delivery_metrics,
                            load_reviews, delivery_summary, write_table, horizontal_bars)
from charts import chart, save

STAGE = "15_analyze_seller_performance"
MIN_ORDERS = 30

print("15 | Seller performance")
orders = add_delivery_metrics(delivered_orders(load_orders())).merge(
    load_reviews(), on="order_id", how="left", validate="one_to_one"
)
items = load_items().merge(orders[["order_id"]], on="order_id", validate="many_to_one")
sellers = items.groupby("seller_id").agg(
    items_sold=("order_item_id", "size"), sales_brl=("price", "sum"),
    freight_brl=("freight_value", "sum"), unique_products=("product_id", "nunique")
).reset_index()
# One row per seller/order; a multi-seller order belongs to each involved seller.
links = items[["seller_id", "order_id"]].drop_duplicates().merge(
    orders[["order_id", "delivery_days", "delay_days", "late_delay_days", "review_score"]],
    on="order_id", validate="many_to_one"
)
performance = delivery_summary(links, "seller_id")
reviews = links.groupby("seller_id").review_score.agg(reviewed_orders="count", mean_review_score="mean").reset_index()
sellers = sellers.merge(performance, on="seller_id", validate="one_to_one").merge(
    reviews, on="seller_id", validate="one_to_one"
)
sellers["sales_share_pct"] = 100 * sellers.sales_brl / sellers.sales_brl.sum()
if not np.isclose(sellers.sales_brl.sum(), orders.items_value.sum(), atol=0.01, rtol=0):
    raise ValueError("Seller sales do not reconcile with the overall sales.")
sellers = sellers.sort_values("sales_brl", ascending=False)
write_table(sellers, "15_seller_performance.csv")
top = sellers.head(10)
horizontal_bars(top.seller_id.str[:9], top.sales_brl / 1000, "Leading sellers by sales",
                "Top 10 | Item sales assigned to the actual seller", STAGE, "top_sellers.png", "BRL thousands")

eligible = sellers.loc[sellers.evaluated_deliveries.ge(MIN_ORDERS)].copy()
# A descriptive review proxy; order-level ratings are not seller-specific.
write_table(eligible.sort_values(["late_rate_pct", "evaluated_deliveries"], ascending=False),
            "15_sellers_with_sufficient_volume.csv")
fig, ax = chart("Seller sales vs late-delivery rate",
                f"Sellers with at least {MIN_ORDERS} evaluated orders | Shared orders may overlap")
if not eligible.empty:
    ax.scatter(eligible.sales_brl, eligible.late_rate_pct, s=22, alpha=0.65, color="#317E83")
    baseline = 100 * orders.delay_days.gt(0).sum() / orders.delay_days.notna().sum()
    ax.axhline(baseline, color="#C56B40", linestyle="--", label=f"Overall order rate: {baseline:.1f}%")
    ax.set_xscale("log")
    ax.legend(frameon=False)
else:
    ax.text(0.5, 0.5, "No seller meets the minimum volume", ha="center", transform=ax.transAxes)
ax.set_xlabel("Seller merchandise sales (BRL, log scale if available)")
ax.set_ylabel("Late delivery rate (%)")
ax.grid(alpha=0.2)
save(fig, STAGE, "seller_sales_vs_late_delivery.png")
print(f"Active sellers: {len(sellers):,} | Sufficient delivery sample: {len(eligible):,}")
print("Review and delay metrics describe linked orders, not causal seller responsibility.")
