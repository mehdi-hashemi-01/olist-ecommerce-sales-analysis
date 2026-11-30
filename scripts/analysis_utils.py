"""Small shared functions for analysis steps 14–24 (no classes)."""
import numpy as np
import pandas as pd

from charts import chart, save
from paths import RAW, PROCESSED, TABLES

DATE_COLUMNS = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date",
]
TEAL = "#317E83"
NAVY = "#244B65"
ORANGE = "#C56B40"


def load_orders():
    # Step 06 preserves every order, even those without item records.
    orders = pd.read_csv(PROCESSED / "order_totals.csv", parse_dates=DATE_COLUMNS)
    customers = pd.read_csv(RAW / "olist_customers_dataset.csv",
                            dtype={"customer_zip_code_prefix": "string"})
    orders = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")
    if orders.order_id.duplicated().any() or orders.customer_unique_id.isna().any():
        raise ValueError("Check order identifiers and customer matches.")
    orders["purchase_month"] = orders.order_purchase_timestamp.dt.strftime("%Y-%m")
    return orders


def delivered_orders(orders):
    delivered = orders.loc[orders.order_status.eq("delivered")].copy()
    if delivered.empty or delivered[["items_value", "order_purchase_timestamp"]].isna().any().any():
        raise ValueError("Delivered orders require valid purchase dates and item values.")
    return delivered


def load_items():
    items = pd.read_csv(RAW / "olist_order_items_dataset.csv")
    if items.duplicated(["order_id", "order_item_id"]).any():
        raise ValueError("Duplicate order item keys.")
    if items[["order_id", "product_id", "seller_id", "price", "freight_value"]].isna().any().any():
        raise ValueError("Missing item identifiers or amounts.")
    return items


def add_categories(items):
    products = pd.read_csv(RAW / "olist_products_dataset.csv",
                           usecols=["product_id", "product_category_name"])
    translations = pd.read_csv(RAW / "product_category_name_translation.csv")
    result = items.merge(products, on="product_id", how="left", validate="many_to_one")
    result = result.merge(translations, on="product_category_name", how="left", validate="many_to_one")
    result["category"] = (result.product_category_name_english
                          .fillna(result.product_category_name).fillna("unknown"))
    return result


def add_delivery_metrics(orders):
    orders = orders.copy()
    elapsed = orders.order_delivered_customer_date - orders.order_purchase_timestamp
    orders["delivery_days"] = elapsed.dt.total_seconds() / 86400
    valid = orders.order_status.eq("delivered") & orders.delivery_days.ge(0)
    orders["delivery_days"] = orders.delivery_days.where(valid)
    actual = orders.order_delivered_customer_date.dt.normalize()
    promise = orders.order_estimated_delivery_date.dt.normalize()
    orders["delay_days"] = (actual - promise).dt.days.where(valid & promise.notna())
    orders["late_delay_days"] = orders.delay_days.where(orders.delay_days.gt(0))
    return orders


def load_reviews():
    reviews = pd.read_csv(RAW / "olist_order_reviews_dataset.csv",
                          parse_dates=["review_creation_date", "review_answer_timestamp"])
    reviews = reviews.loc[reviews.review_score.between(1, 5)].copy()
    # Keep one valid review per order: latest answer, then latest creation,
    # then review_id as a deterministic tie breaker.
    reviews = reviews.sort_values(
        ["review_answer_timestamp", "review_creation_date", "review_id"],
        na_position="first"
    ).drop_duplicates("order_id", keep="last")
    return reviews[["order_id", "review_score"]]


def write_table(frame, filename, index=False):
    frame.to_csv(TABLES / filename, index=index, float_format="%.6f")


def horizontal_bars(labels, values, title, subtitle, stage, filename, xlabel, signed=False):
    labels = list(labels)
    values = np.asarray(values, dtype=float)
    fig, ax = chart(title, subtitle, height=max(4.5, 2.2 + 0.30 * len(labels)))
    fig.subplots_adjust(left=0.36)
    if len(labels):
        colors = [TEAL if value >= 0 else ORANGE for value in values] if signed else TEAL
        bars = ax.barh(labels, values, color=colors, height=0.62)
        ax.invert_yaxis()
        ax.axvline(0, color="#8193A0", linewidth=0.8)
        ax.bar_label(bars, labels=[f"{v:+,.1f}" if signed else f"{v:,.1f}" for v in values],
                     fontsize=9, padding=4)
        ax.margins(x=0.24)
    else:
        ax.text(0.5, 0.5, "No eligible records", transform=ax.transAxes, ha="center")
    ax.set_xlabel(xlabel)
    save(fig, stage, filename)


def delivery_summary(frame, group):
    # Only evaluable deliveries enter the late-rate denominator.
    data = frame.copy()
    # Numeric flags give a consistent denominator across pandas versions.
    data["late_number"] = data.delay_days.gt(0).astype(float).where(data.delay_days.notna())
    result = data.groupby(group, dropna=False, observed=True).agg(
        orders=("order_id", "nunique"),
        evaluated_deliveries=("late_number", "count"),
        late_orders=("late_number", "sum"),
        median_delivery_days=("delivery_days", "median"),
        median_late_delay_days=("late_delay_days", "median"),
    ).reset_index()
    result["late_rate_pct"] = 100 * result.late_orders.div(result.evaluated_deliveries.replace(0, np.nan))
    return result
