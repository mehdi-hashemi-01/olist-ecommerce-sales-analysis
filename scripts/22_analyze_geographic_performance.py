import numpy as np
import pandas as pd

from analysis_utils import load_orders, delivered_orders, load_items, add_delivery_metrics, delivery_summary, write_table, horizontal_bars
from charts import chart, save
from paths import RAW, PROCESSED

STAGE = "22_analyze_geographic_performance"
EARTH_RADIUS_KM = 6371.0

print("22 | Geographic performance and approximate shipping distance")
orders = add_delivery_metrics(delivered_orders(load_orders()))
geo = pd.read_csv(RAW / "olist_geolocation_dataset.csv",
                  dtype={"geolocation_zip_code_prefix": "string"})
# Approximate Brazil mainland bounding box; discard clear coordinate anomalies.
valid = geo.geolocation_lat.between(-34, 6) & geo.geolocation_lng.between(-74, -34)
geo_valid = geo.loc[valid, ["geolocation_zip_code_prefix", "geolocation_state",
                          "geolocation_lat", "geolocation_lng"]].dropna().drop_duplicates()
# One coordinate per postal prefix + state prevents many-to-many joins.
locations = geo_valid.groupby(["geolocation_zip_code_prefix", "geolocation_state"]).agg(
    lat=("geolocation_lat", "median"), lon=("geolocation_lng", "median")
).reset_index()
customer_geo = locations.rename(columns={
    "geolocation_zip_code_prefix": "customer_zip_code_prefix",
    "geolocation_state": "customer_state", "lat": "customer_lat", "lon": "customer_lon"
})
orders = orders.merge(customer_geo, on=["customer_zip_code_prefix", "customer_state"],
                      how="left", validate="many_to_one")
sellers = pd.read_csv(RAW / "olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": "string"})
seller_geo = locations.rename(columns={
    "geolocation_zip_code_prefix": "seller_zip_code_prefix",
    "geolocation_state": "seller_state", "lat": "seller_lat", "lon": "seller_lon"
})
sellers = sellers.merge(seller_geo, on=["seller_zip_code_prefix", "seller_state"],
                        how="left", validate="many_to_one")
items = load_items().merge(
    orders[["order_id", "customer_state", "customer_lat", "customer_lon"]],
    on="order_id", validate="many_to_one"
).merge(sellers[["seller_id", "seller_state", "seller_lat", "seller_lon"]],
        on="seller_id", how="left", validate="many_to_one")

# Haversine distance between postal-area centers; not actual road distance.
lat1, lon1 = np.radians(items.customer_lat), np.radians(items.customer_lon)
lat2, lon2 = np.radians(items.seller_lat), np.radians(items.seller_lon)
a = np.sin((lat2-lat1)/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin((lon2-lon1)/2)**2
items["distance_km"] = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
distance = items.groupby("order_id").agg(
    item_rows=("order_item_id", "size"), mapped_items=("distance_km", "count"),
    max_distance_km=("distance_km", "max"), mean_distance_km=("distance_km", "mean")
).reset_index()
# Require all item routes mapped before using an order-level maximum.
complete = distance.mapped_items.eq(distance.item_rows)
distance.loc[~complete, ["max_distance_km", "mean_distance_km"]] = np.nan
orders = orders.merge(distance, on="order_id", how="left", validate="one_to_one")
orders[["order_id", "item_rows", "mapped_items", "max_distance_km", "mean_distance_km"]].to_csv(
    PROCESSED / "22_order_distances.csv", index=False, float_format="%.6f"
)

states = orders.groupby("customer_state", dropna=False).agg(
    orders=("order_id", "size"), customers=("customer_unique_id", "nunique"),
    sales_brl=("items_value", "sum"), median_lat=("customer_lat", "median"),
    median_lon=("customer_lon", "median"), mapped_orders=("max_distance_km", "count")
).reset_index()
states = states.merge(delivery_summary(orders, "customer_state").drop(columns="orders"),
                      on="customer_state", validate="one_to_one")
states["sales_share_pct"] = 100 * states.sales_brl / states.sales_brl.sum()
states["distance_coverage_pct"] = 100 * states.mapped_orders / states.orders
seller_states = sellers.groupby("seller_state", dropna=False).seller_id.nunique().rename("registered_sellers").reset_index()
active = items.groupby("seller_state", dropna=False).agg(
    active_sellers=("seller_id", "nunique"), sales_brl=("price", "sum")
).reset_index()
seller_states = seller_states.merge(active, on="seller_state", how="outer", validate="one_to_one").fillna(0)
write_table(states.sort_values("sales_brl", ascending=False), "22_customer_state_performance.csv")
write_table(seller_states.sort_values("sales_brl", ascending=False), "22_seller_state_performance.csv")

def distance_bands(series):
    return pd.cut(series, [-0.001, 100, 500, 1000, 2000, np.inf],
                  labels=["0–100", "100–500", "500–1000", "1000–2000", "Over 2000"])

items["distance_band_km"] = distance_bands(items.distance_km)
item_bands = items.groupby("distance_band_km", observed=True).agg(
    items=("order_item_id", "size"), median_freight_brl=("freight_value", "median"),
    mean_freight_brl=("freight_value", "mean")
).reset_index()
orders["distance_band_km"] = distance_bands(orders.max_distance_km)
order_bands = delivery_summary(orders.dropna(subset=["max_distance_km"]), "distance_band_km")
write_table(item_bands, "22_distance_and_freight.csv")
write_table(order_bands, "22_distance_and_delivery.csv")
coverage = pd.DataFrame([{
    "geolocation_rows": len(geo), "rows_within_bounding_box": int(valid.sum()),
    "unique_valid_location_rows": len(geo_valid), "postal_prefix_state_centers": len(locations),
    "delivered_items": len(items), "mapped_items": int(items.distance_km.notna().sum()),
    "delivered_orders": len(orders), "fully_mapped_orders": int(orders.max_distance_km.notna().sum()),
    "fully_mapped_order_pct": 100 * orders.max_distance_km.notna().mean()
}])
write_table(coverage, "22_geolocation_coverage.csv")

top = states.nlargest(10, "sales_brl")
horizontal_bars(top.customer_state, top.sales_brl/1000, "Leading customer states",
                "Top 10 states by delivered merchandise sales", STAGE,
                "sales_by_state.png", "BRL thousands")
fig, ax = chart("Geographic distribution of sales", "State markers at median matched customer coordinates | Size = sales")
mapped = states.dropna(subset=["median_lat", "median_lon"])
if not mapped.empty and mapped.sales_brl.max() > 0:
    sizes = 30 + 650 * mapped.sales_brl / mapped.sales_brl.max()
    ax.scatter(mapped.median_lon, mapped.median_lat, s=sizes, color="#317E83", alpha=.52, edgecolors="#244B65")
    for row in mapped.itertuples(index=False):
        ax.annotate(row.customer_state, (row.median_lon, row.median_lat), xytext=(3, 3),
                    textcoords="offset points", fontsize=8)
else:
    ax.text(.5, .5, "No matched state coordinates", transform=ax.transAxes, ha="center")
ax.set(xlabel="Longitude", ylabel="Latitude", xlim=(-76, -32), ylim=(-36, 8))
ax.grid(alpha=.2)
save(fig, STAGE, "geographic_sales_distribution.png")
horizontal_bars(item_bands.distance_band_km.astype(str), item_bands.median_freight_brl,
                "Freight by approximate shipping distance", "Item-level distances between postal-area centers",
                STAGE, "distance_vs_freight.png", "Median freight (BRL)")
order_bands = order_bands.dropna(subset=["median_delivery_days"])
horizontal_bars(order_bands.distance_band_km.astype(str), order_bands.median_delivery_days,
                "Delivery time by shipping distance", "Order-level maximum distance | Fully mapped orders only",
                STAGE, "distance_vs_delivery_time.png", "Median delivery days")
print(coverage.round(2).to_string(index=False))
print("Approximate straight-line distances, not actual road or carrier routes.")
