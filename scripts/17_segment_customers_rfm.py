import numpy as np
import pandas as pd

from analysis_utils import load_orders, delivered_orders, write_table, horizontal_bars
from charts import chart, save
from paths import PROCESSED

STAGE = "17_segment_customers_rfm"
RECENT_DAYS = 90

print("17 | RFM customer segmentation")
orders = delivered_orders(load_orders())
snapshot = orders.order_purchase_timestamp.max().normalize() + pd.Timedelta(days=1)
rfm = orders.groupby("customer_unique_id").agg(
    first_purchase=("order_purchase_timestamp", "min"),
    last_purchase=("order_purchase_timestamp", "max"),
    frequency=("order_id", "nunique"), monetary_brl=("items_value", "sum")
).reset_index()
rfm["recency_days"] = (snapshot - rfm.last_purchase.dt.normalize()).dt.days
# Frequency is heavily concentrated at 1 in Olist, so do not force quintiles.
high_spend = rfm.monetary_brl.quantile(.75)
recent = rfm.recency_days.le(RECENT_DAYS)
repeat = rfm.frequency.ge(2)
high = rfm.monetary_brl.ge(high_spend)
rfm["segment"] = np.select(
    [recent & repeat & high, recent & repeat, ~recent & repeat,
     recent & ~repeat & high, recent & ~repeat, ~recent & ~repeat & high],
    ["Recent high-value repeat", "Recent repeat", "Inactive repeat",
     "Recent high-value one-time", "Recent one-time", "Inactive high-value one-time"],
    default="Inactive one-time"
)
summary = rfm.groupby("segment").agg(
    customers=("customer_unique_id", "size"),
    total_sales_brl=("monetary_brl", "sum"),
    median_recency_days=("recency_days", "median"),
    mean_frequency=("frequency", "mean"),
    mean_monetary_brl=("monetary_brl", "mean")
).reset_index().sort_values("customers", ascending=False)
summary["customer_share_pct"] = 100 * summary.customers / len(rfm)
summary["sales_share_pct"] = 100 * summary.total_sales_brl / rfm.monetary_brl.sum()
rfm.to_csv(PROCESSED / "17_customer_rfm.csv", index=False, float_format="%.6f")
write_table(summary, "17_rfm_segments.csv")
write_table(pd.DataFrame([{"snapshot_date": snapshot.date(), "recent_days": RECENT_DAYS,
                           "high_spend_threshold_brl": high_spend, "frequency_repeat_min": 2}]),
            "17_rfm_settings.csv")
horizontal_bars(summary.segment, summary.customer_share_pct, "Customer segments by size",
                "Rule-based RFM | Delivered orders | Historical snapshot", STAGE,
                "segment_customer_share.png", "Customers (%)")
fig, ax = chart("Customer share vs sales share", "RFM segments | Each buyer belongs to one segment", height=5.8)
fig.subplots_adjust(left=.38)
y = np.arange(len(summary))
ax.barh(y-.18, summary.customer_share_pct, height=.32, label="Customers", color="#244B65")
ax.barh(y+.18, summary.sales_share_pct, height=.32, label="Sales", color="#317E83")
ax.set_yticks(y, summary.segment)
ax.invert_yaxis()
ax.set_xlabel("Share (%)")
ax.legend(frameon=False)
save(fig, STAGE, "segment_customer_vs_sales_share.png")
print(f"Snapshot: {snapshot.date()} | High-value threshold: R$ {high_spend:,.2f}")
print(summary[["segment", "customers", "customer_share_pct", "sales_share_pct"]].round(2).to_string(index=False))
