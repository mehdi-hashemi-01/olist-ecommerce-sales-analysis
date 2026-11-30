import numpy as np
import pandas as pd

from analysis_utils import (load_orders, delivered_orders, load_items, add_categories,
                            add_delivery_metrics, load_reviews, write_table, horizontal_bars)
from charts import chart, save

STAGE = "20_analyze_customer_satisfaction"
MIN_CATEGORY_REVIEWS = 100

print("20 | Customer satisfaction")
orders = add_delivery_metrics(delivered_orders(load_orders()))
orders = orders.merge(load_reviews(), on="order_id", how="left", validate="one_to_one")
reviewed = orders.dropna(subset=["review_score"]).copy()
if reviewed.empty:
    raise ValueError("No valid order reviews.")
reviewed["negative_review"] = reviewed.review_score.le(2)
reviewed["freight_share_pct"] = 100 * reviewed.freight_value.div(reviewed.items_value + reviewed.freight_value).where(
    (reviewed.items_value + reviewed.freight_value).gt(0))
reviewed["delivery_outcome"] = np.select(
    [reviewed.delay_days.lt(0), reviewed.delay_days.eq(0), reviewed.delay_days.gt(0)],
    ["Early", "On promised day", "Late"], default="Unknown"
)
reviewed["freight_band"] = pd.cut(reviewed.freight_share_pct, [-np.inf, 10, 20, 30, np.inf],
                                 labels=["0–10%", "10–20%", "20–30%", "Over 30%"])

def review_summary(frame, key):
    summary = frame.groupby(key, dropna=False, observed=True).agg(
        reviewed_orders=("order_id", "nunique"), mean_review_score=("review_score", "mean"),
        negative_reviews=("negative_review", "sum"), median_delivery_days=("delivery_days", "median")
    ).reset_index()
    summary["negative_review_rate_pct"] = 100 * summary.negative_reviews / summary.reviewed_orders
    return summary

distribution = reviewed.review_score.value_counts().reindex(range(1, 6), fill_value=0).rename("reviewed_orders").reset_index()
distribution.columns = ["review_score", "reviewed_orders"]
distribution["share_pct"] = 100 * distribution.reviewed_orders / len(reviewed)
write_table(distribution, "20_review_score_distribution.csv")
delivery = review_summary(reviewed, "delivery_outcome")
write_table(delivery, "20_reviews_by_delivery_outcome.csv")
write_table(review_summary(reviewed, "freight_band"), "20_reviews_by_freight_share.csv")

items = add_categories(load_items().merge(reviewed[["order_id"]], on="order_id", validate="many_to_one"))
links = items[["category", "order_id"]].drop_duplicates().merge(
    reviewed[["order_id", "review_score", "negative_review", "delivery_days"]],
    on="order_id", validate="many_to_one"
)
categories = review_summary(links, "category").sort_values("negative_review_rate_pct", ascending=False)
write_table(categories, "20_reviews_by_category.csv")
write_table(pd.DataFrame([{
    "delivered_orders": len(orders), "reviewed_delivered_orders": len(reviewed),
    "review_coverage_pct": 100 * len(reviewed) / len(orders),
    "mean_review_score": reviewed.review_score.mean(),
    "negative_review_rate_pct": 100 * reviewed.negative_review.mean(),
}]), "20_review_kpis.csv")

fig, ax = chart("How did customers rate their orders?", "One valid review per delivered order | Latest answer retained")
bars = ax.bar(distribution.review_score, distribution.share_pct,
              color=["#C56B40", "#D59B72", "#AEBBC1", "#77A9A6", "#317E83"], width=.64)
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in distribution.share_pct], padding=4)
ax.set_xticks(range(1, 6))
ax.set_xlabel("Review score")
ax.set_ylabel("Reviewed orders (%)")
ax.margins(y=.13)
save(fig, STAGE, "review_distribution.png")

fig, ax = chart("Delivery time by review score", "Valid delivery durations | Boxes show median and IQR | Outliers hidden")
groups = [reviewed.loc[reviewed.review_score.eq(score), "delivery_days"].dropna() for score in range(1, 6)]
boxes = ax.boxplot(groups, patch_artist=True, showfliers=False)
for box in boxes["boxes"]:
    box.set_facecolor("#A8D0CE")
for median in boxes["medians"]:
    median.set_color("#244B65")
ax.set_xticks(range(1, 6), [str(s) for s in range(1, 6)])
ax.set_xlabel("Review score")
ax.set_ylabel("Delivery time (days)")
save(fig, STAGE, "delivery_duration_by_score.png")
plot = delivery.set_index("delivery_outcome").reindex(["Early", "On promised day", "Late"]).dropna().reset_index()
horizontal_bars(plot.delivery_outcome, plot.negative_review_rate_pct, "Negative reviews by delivery outcome",
                "Negative review = score 1 or 2 | Valid promised and actual dates",
                STAGE, "negative_reviews_by_delivery.png", "Negative reviews (%)")
top = categories.loc[categories.reviewed_orders.ge(MIN_CATEGORY_REVIEWS)].head(10)
horizontal_bars(top.category.str.replace("_", " ").str.title(), top.negative_review_rate_pct,
                "Categories with frequent negative reviews", f"At least {MIN_CATEGORY_REVIEWS} reviewed orders | Order-category links",
                STAGE, "negative_reviews_by_category.png", "Negative reviews (%)")
print(f"Reviewed delivered orders: {len(reviewed):,}/{len(orders):,}")
print(delivery.round(2).to_string(index=False))
print("Category results are associations based on order-level reviews, not item-specific ratings.")
