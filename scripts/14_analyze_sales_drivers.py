import pandas as pd
import numpy as np

from analysis_utils import load_orders, delivered_orders, load_items, add_categories, write_table, horizontal_bars
from charts import chart, save

STAGE = "14_analyze_sales_drivers"
MONTH_A = "2017-10"
MONTH_B = "2017-11"

print("14 | Sales growth drivers")
orders = delivered_orders(load_orders())
orders["first_purchase"] = orders.groupby("customer_unique_id").order_purchase_timestamp.transform("min")
orders["buyer_type"] = np.where(
    orders.first_purchase.dt.strftime("%Y-%m").eq(orders.purchase_month),
    "First-observed purchase month", "Returning buyer from earlier month"
)
selected = orders.loc[orders.purchase_month.isin([MONTH_A, MONTH_B])].copy()
selected["city_state"] = selected.customer_city.fillna("Unknown") + " / " + selected.customer_state.fillna("?")
items = add_categories(load_items().merge(selected[["order_id", "purchase_month"]],
                                           on="order_id", how="inner", validate="many_to_one"))
monthly = selected.groupby("purchase_month").agg(
    orders=("order_id", "size"), sales=("items_value", "sum"), items=("item_count", "sum")
).reindex([MONTH_A, MONTH_B])
if monthly.orders.isna().any() or monthly.orders.le(0).any():
    raise ValueError("Both comparison months must contain delivered orders.")
a, b = monthly.loc[MONTH_A], monthly.loc[MONTH_B]
aov_a, aov_b = a.sales / a.orders, b.sales / b.orders
volume_effect = (b.orders - a.orders) * aov_a
aov_effect = b.orders * (aov_b - aov_a)
delta = b.sales - a.sales

effects = pd.DataFrame({
    "component": ["Order volume effect", "Average order value effect"],
    "change_brl": [volume_effect, aov_effect]
})
if not np.isclose(effects.change_brl.sum(), delta, atol=0.01, rtol=0):
    raise ValueError("Sales growth decomposition does not reconcile.")
write_table(effects, "14_sales_growth_effects.csv")
print(f"Sales change: R$ {delta:,.2f} | Volume: R$ {volume_effect:,.2f} | AOV: R$ {aov_effect:,.2f}")

# Contribution tables reconcile independently to the same total change.
for group, frame, value, name in [
    ("category", items, "price", "category"),
    ("customer_state", selected, "items_value", "state"),
    ("city_state", selected, "items_value", "city"),
    ("buyer_type", selected, "items_value", "buyer_type"),
    ("product_id", items, "price", "product"),
]:
    summary = frame.groupby([group, "purchase_month"], dropna=False)[value].sum().unstack()
    summary = summary.reindex(columns=[MONTH_A, MONTH_B]).fillna(0).reset_index()
    summary = summary.rename(columns={MONTH_A: "sales_oct_brl", MONTH_B: "sales_nov_brl"})
    summary["sales_change_brl"] = summary.sales_nov_brl - summary.sales_oct_brl
    summary["contribution_pct_of_net_growth"] = 100 * summary.sales_change_brl / delta if delta else np.nan
    summary = summary.sort_values("sales_change_brl", ascending=False)
    if not np.isclose(summary.sales_change_brl.sum(), delta, atol=0.01, rtol=0):
        raise ValueError(f"{name} contributions do not reconcile.")
    write_table(summary, f"14_growth_by_{name}.csv")
    if name in ["category", "state"]:
        # Largest positive and negative contributions, not just top sales.
        top = summary.loc[summary.sales_change_brl.abs().nlargest(10).index].sort_values("sales_change_brl", ascending=False)
        labels = top[group].astype(str)
        if name == "category":
            labels = labels.str.replace("_", " ").str.title()
        horizontal_bars(labels,
                        top.sales_change_brl / 1000, f"Sales growth by {name}",
                        f"{MONTH_A} to {MONTH_B} | Largest absolute contributions",
                        STAGE, f"growth_by_{name}.png", "Change in merchandise sales (BRL thousands)", signed=True)

# Compare order volume by acquisition-month status as well as sales.
buyer_volume = selected.groupby(["purchase_month", "buyer_type"]).agg(
    orders=("order_id", "size"), unique_buyers=("customer_unique_id", "nunique"),
    sales_brl=("items_value", "sum")
).reset_index()
write_table(buyer_volume, "14_buyer_type_volume.csv")

# Continue step 13: attribute the matched-product mix effect to individual
# products and categories using the same midpoint weights.
product_month = items.groupby(["product_id", "category", "purchase_month"]).agg(
    units=("price", "size"), average_price=("price", "mean")
)
october = product_month.xs(MONTH_A, level="purchase_month")
november = product_month.xs(MONTH_B, level="purchase_month")
matched = october.join(november, how="inner", lsuffix="_oct", rsuffix="_nov").reset_index()
if not matched.empty:
    matched["unit_share_oct"] = matched.units_oct / matched.units_oct.sum()
    matched["unit_share_nov"] = matched.units_nov / matched.units_nov.sum()
    matched["matched_price_effect_brl"] = (matched.unit_share_oct + matched.unit_share_nov) / 2 * (
        matched.average_price_nov - matched.average_price_oct)
    matched["matched_mix_effect_brl"] = (matched.average_price_oct + matched.average_price_nov) / 2 * (
        matched.unit_share_nov - matched.unit_share_oct)
    matched = matched.sort_values("matched_mix_effect_brl")
    category_mix = matched.groupby("category").agg(
        matched_products=("product_id", "nunique"),
        matched_price_effect_brl=("matched_price_effect_brl", "sum"),
        matched_mix_effect_brl=("matched_mix_effect_brl", "sum")
    ).reset_index().sort_values("matched_mix_effect_brl")
    matched_change = ((matched.unit_share_nov * matched.average_price_nov).sum()
                      - (matched.unit_share_oct * matched.average_price_oct).sum())
    if not np.isclose(matched_change, matched.matched_price_effect_brl.sum()
                      + matched.matched_mix_effect_brl.sum(), atol=1e-6, rtol=0):
        raise ValueError("Matched-product price/mix effects do not reconcile.")
    write_table(matched, "14_matched_product_price_mix.csv")
    write_table(category_mix, "14_matched_mix_by_category.csv")
    top = category_mix.loc[category_mix.matched_mix_effect_brl.abs().nlargest(10).index]
    top = top.sort_values("matched_mix_effect_brl", ascending=False)
    horizontal_bars(top.category.str.replace("_", " ").str.title(), top.matched_mix_effect_brl,
                    "Product mix contributions by category",
                    "Matched products only | Midpoint unit-share decomposition",
                    STAGE, "matched_mix_by_category.png", "Change in mean price (BRL per matched item)", signed=True)
    print(f"Matched products: {len(matched):,} | Mix effect: R$ {matched.matched_mix_effect_brl.sum():,.2f} per matched item")
else:
    print("No products sold in both months; matched price-mix decomposition skipped.")

# Compare daily order volume; no assumption that a campaign caused the peak.
selected["day"] = selected.order_purchase_timestamp.dt.day
daily = selected.groupby(["purchase_month", "day"]).agg(
    orders=("order_id", "size"), sales_brl=("items_value", "sum")
)
all_days = pd.MultiIndex.from_tuples(
    [(month, day) for month in [MONTH_A, MONTH_B]
     for day in range(1, pd.Period(month, freq="M").days_in_month + 1)],
    names=["purchase_month", "day"]
)
daily = daily.reindex(all_days, fill_value=0).reset_index()
write_table(daily, "14_daily_sales_comparison.csv")
fig, ax = chart("Daily order volume", f"{MONTH_A} vs {MONTH_B} | Delivered orders by purchase day")
for month, group in daily.groupby("purchase_month"):
    ax.plot(group.day, group.orders, marker="o", markersize=3, label=month)
ax.set_xlabel("Day of month")
ax.set_ylabel("Orders")
ax.legend(frameon=False)
ax.grid(axis="y", alpha=0.2)
save(fig, STAGE, "daily_orders.png")

# Waterfall: starting sales, two effects, ending sales.
fig, ax = chart("What drove November sales growth?", "Delivered orders | Sequential volume and AOV decomposition")
values = [a.sales, volume_effect, aov_effect, b.sales]
running = [0, a.sales, a.sales + volume_effect, 0]
bottoms = [0, min(running[1], running[1]+values[1]), min(running[2], running[2]+values[2]), 0]
bars = ax.bar(["Oct sales", "Order volume", "AOV", "Nov sales"], np.abs(values), bottom=bottoms,
              color=["#244B65", "#317E83" if volume_effect >= 0 else "#C56B40",
                     "#317E83" if aov_effect >= 0 else "#C56B40", "#244B65"], width=0.6)
ax.bar_label(bars, labels=[f"{v/1000:+,.1f}k" if i in (1, 2) else f"{v/1000:,.1f}k" for i, v in enumerate(values)], padding=4)
ax.set_ylabel("Merchandise sales (BRL)")
ax.margins(y=0.15)
save(fig, STAGE, "sales_growth_waterfall.png")
print("Saved contribution tables and figures.")
