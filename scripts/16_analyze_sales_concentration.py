import math
import pandas as pd

from analysis_utils import load_orders, delivered_orders, load_items, add_categories, write_table
from charts import chart, save
from paths import PROCESSED

STAGE = "16_analyze_sales_concentration"

print("16 | Pareto and sales concentration")
orders = delivered_orders(load_orders())
items = add_categories(load_items().merge(orders[["order_id"]], on="order_id", validate="many_to_one"))
summary = []
fig, ax = chart("How concentrated is merchandise sales?", "Cumulative share of sales | Entities ranked by sales")
for label, frame, key, amount in [
    ("Products", items, "product_id", "price"),
    ("Sellers", items, "seller_id", "price"),
    ("Customers", orders, "customer_unique_id", "items_value"),
    ("Categories", items, "category", "price")
]:
    sales = frame.groupby(key, dropna=False)[amount].sum().sort_values(ascending=False)
    total = sales.sum()
    if total <= 0 or sales.lt(0).any():
        raise ValueError("Pareto analysis requires nonnegative sales and positive total.")
    ranked = sales.rename("sales_brl").reset_index()
    ranked["rank"] = range(1, len(ranked)+1)
    ranked["cumulative_sales_pct"] = 100 * ranked.sales_brl.cumsum() / total
    ranked["cumulative_entities_pct"] = 100 * ranked["rank"] / len(ranked)
    count_80 = int(ranked.cumulative_sales_pct.ge(80).idxmax()) + 1
    count_20 = math.ceil(0.20 * len(ranked))
    summary.append({
        "entity": label, "entity_count": len(ranked),
        "entities_for_80pct_sales": count_80,
        "entity_share_for_80pct_sales": 100 * count_80 / len(ranked),
        "sales_share_top_20pct_entities": 100 * ranked.sales_brl.head(count_20).sum() / total,
        "sales_share_top_10_entities": 100 * ranked.sales_brl.head(10).sum() / total,
        "sales_brl": total,
    })
    # Full rankings are local intermediate files; keep compact reports for GitHub.
    ranked.to_csv(PROCESSED / f"16_ranked_{label.lower()}.csv", index=False, float_format="%.6f")
    write_table(ranked.head(100), f"16_top_{label.lower()}.csv")
    ax.plot([0, *ranked.cumulative_entities_pct], [0, *ranked.cumulative_sales_pct], label=label, linewidth=2)
ax.axhline(80, color="#C56B40", linestyle="--", linewidth=1)
ax.axvline(20, color="#C56B40", linestyle=":", linewidth=1)
ax.set(xlabel="Cumulative share of ranked entities (%)", ylabel="Cumulative sales share (%)", xlim=(0, 100), ylim=(0, 101))
ax.legend(frameon=False)
ax.grid(alpha=.2)
save(fig, STAGE, "sales_concentration.png")
summary = pd.DataFrame(summary)
write_table(summary, "16_concentration_summary.csv")
print(summary.round(2).to_string(index=False))
