import numpy as np
import pandas as pd

from analysis_utils import load_orders, delivered_orders, write_table, horizontal_bars
from charts import chart, save
from paths import RAW

STAGE = "19_analyze_payment_behavior"
TOLERANCE_BRL = 0.02

print("19 | Payment behavior and reconciliation")
orders = delivered_orders(load_orders())
payments = pd.read_csv(RAW / "olist_order_payments_dataset.csv")
if payments.duplicated(["order_id", "payment_sequential"]).any():
    raise ValueError("Review duplicate payment keys before aggregation.")
if payments[["order_id", "payment_type", "payment_value"]].isna().any().any():
    raise ValueError("Review missing payment identifiers and amounts.")
payments = payments.merge(orders[["order_id"]], on="order_id", validate="many_to_one")
payment_summary = payments.groupby("payment_type").agg(
    payment_entries=("payment_sequential", "size"), linked_orders=("order_id", "nunique"),
    payment_value_brl=("payment_value", "sum")
).reset_index().sort_values("payment_value_brl", ascending=False)
payment_summary["payment_value_share_pct"] = 100 * payment_summary.payment_value_brl / payment_summary.payment_value_brl.sum()
write_table(payment_summary, "19_payment_methods.csv")

by_order = payments.groupby("order_id").agg(
    payment_entries=("payment_sequential", "size"), payment_methods=("payment_type", "nunique"),
    single_method=("payment_type", "first"), paid_brl=("payment_value", "sum"),
    max_declared_installments=("payment_installments", "max")
).reset_index()
orders = orders.merge(by_order, on="order_id", how="left", validate="one_to_one")
orders["payment_group"] = np.where(orders.payment_methods.gt(1), "multiple_methods",
                                   orders.single_method.fillna("missing_payment"))
orders["expected_brl"] = orders.items_value + orders.freight_value
orders["difference_brl"] = orders.paid_brl - orders.expected_brl
orders["reconciliation"] = np.select(
    [orders.paid_brl.isna(), orders.difference_brl.abs().le(TOLERANCE_BRL),
     orders.difference_brl.gt(TOLERANCE_BRL)],
    ["Missing payment record", "Within tolerance", "Paid amount above expected"],
    default="Paid amount below expected"
)
summary = orders.groupby("payment_group").agg(
    orders=("order_id", "size"), merchandise_sales_brl=("items_value", "sum"),
    average_order_value_brl=("items_value", "mean"), mean_paid_brl=("paid_brl", "mean")
).reset_index().sort_values("orders", ascending=False)
summary["order_share_pct"] = 100 * summary.orders / len(orders)
installments = orders.groupby("max_declared_installments", dropna=False).agg(
    orders=("order_id", "size"), average_order_value_brl=("items_value", "mean"),
    mean_paid_brl=("paid_brl", "mean")
).reset_index()
recon = orders.groupby("reconciliation").agg(
    orders=("order_id", "size"), expected_brl=("expected_brl", "sum"),
    paid_brl=("paid_brl", lambda x: x.sum(min_count=1))
).reset_index()
recon["order_share_pct"] = 100 * recon.orders / len(orders)
write_table(summary, "19_order_payment_groups.csv")
write_table(installments, "19_installment_behavior.csv")
write_table(recon, "19_reconciliation_summary.csv")
exceptions = orders.loc[orders.reconciliation.ne("Within tolerance"),
                        ["order_id", "payment_group", "expected_brl", "paid_brl", "difference_brl", "reconciliation"]]
write_table(exceptions, "19_reconciliation_exceptions.csv")
horizontal_bars(payment_summary.payment_type, payment_summary.payment_value_share_pct,
                "Payment value by method", "Delivered orders | Share of sums recorded in payment entries",
                STAGE, "payment_value_share.png", "Recorded payment value (%)")
fig, ax = chart("Order value by declared installments", "Largest installment count per order | Merchandise only")
valid = installments.dropna(subset=["max_declared_installments"])
ax.plot(valid.max_declared_installments, valid.average_order_value_brl, marker="o", color="#317E83")
ax.set_xlabel("Maximum declared installment count")
ax.set_ylabel("Average merchandise order value (BRL)")
ax.grid(alpha=.2)
save(fig, STAGE, "installments_and_order_value.png")
print(summary.round(2).to_string(index=False))
print(recon.round(2).to_string(index=False))
print("Payment differences are reconciliation flags, not proof of fraud or refunds.")
