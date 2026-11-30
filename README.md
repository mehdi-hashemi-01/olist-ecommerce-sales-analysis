<div align="center">

# Olist E-Commerce Sales Analysis

**Sales growth, customer retention, seller performance and fulfillment in Brazilian e-commerce**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-2.2+-150458?logo=pandas&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-Statistics-8CAAE6?logo=scipy&logoColor=white)
[![Dataset](https://img.shields.io/badge/Dataset-Olist-087E8B)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
![Analysis](https://img.shields.io/badge/Analysis-24_steps-25665B)

[Overview](#overview) · [Results](#results) · [Business recommendations](#business-recommendations) · [Definitions and limitations](#definitions-and-limitations) · [Dataset](#dataset) · [Script guide](#script-guide) · [Run locally](#run-locally)

</div>

## Overview

November 2017 was Olist's strongest sales month in the dataset, but the increase in sales came with smaller average orders and more late deliveries. I wanted to understand where that growth came from, whether buyers returned after their first purchase, and which parts of the fulfillment process deserved closer attention.

The project follows 99,441 orders across nine related tables, from the initial data checks to sales decomposition, seller performance, customer segmentation, cohort retention and statistical testing. The 24 numbered Python scripts export CSV reports and PNG charts so that the findings can be traced back to the calculations.

## Results

| Business question | Result | Detail |
|:--|:--|:--|
| How much merchandise was sold? | **R$ 13,221,498.11** across **96,478 delivered orders**, averaging **R$ 137.04** per order. Freight totaled R$ 2,198,275.64. | [Sales KPIs](reports/tables/07_sales_kpis.csv) |
| Which purchase month led sales? | **November 2017**, with R$ 987,765.37 in merchandise sales. | [Monthly totals and growth](reports/tables/08_monthly_sales.csv) |
| How often did buyers return? | **2,801 of 93,358 buyers (3.00%)** placed at least two delivered orders within the observation window. | [Customer KPIs](reports/tables/10_customer_kpis.csv) |
| How often did deliveries miss the promise? | **6,534 of 96,470 evaluated orders (6.77%)** arrived after the promised calendar day. The other eight delivered orders lack an actual delivery timestamp. | [Delivery outcomes](reports/tables/05_delivery_outcomes.csv) |
| How often did customers buy again within 90 days? | **2.34%** of 69,406 eligible buyers. | [Fixed-window repeat rates](reports/tables/18_fixed_window_repeat_rates.csv) |
| How did late delivery relate to satisfaction? | **62.42%** of reviewed late orders received a score of 1 or 2, compared with 9.27% of orders delivered on or before the promise. | [Reviews by delivery outcome](reports/tables/20_reviews_by_delivery_outcome.csv) |
| How many orders were canceled or unavailable? | **1,234 orders (1.24%)**. | [Unsuccessful orders](reports/tables/24_unsuccessful_order_kpis.csv) |
| Which city and category led merchandise sales? | **São Paulo / SP** led cities with R$ 1,859,556.83. **Health & Beauty** led categories with R$ 1,233,131.72. | [Cities](reports/tables/11_city_sales.csv) · [Categories](reports/tables/12_category_sales.csv) |

### Order coverage and data quality

The nine source tables include **99,441 orders** and **112,650 order items**. Aggregating items by order ID before the join preserves all 99,441 order rows. Of those orders, 98,666 have item records and 775 have none. All 96,478 delivered orders have item values and together account for **110,197 items sold**. Sales are the sum of item prices in BRL. Freight is reported separately. [Table inventory](reports/tables/table_inventory.csv) · [Join checks](reports/tables/06_item_join_checks.csv) · [Sales KPIs](reports/tables/07_sales_kpis.csv)

All nonempty values in the five order timestamp columns parsed successfully. Of 2,965 orders missing a customer delivery timestamp, only **eight** have delivered status. Another six orders have canceled status and a recorded delivery date. The eight delivered orders count toward sales and are excluded from duration and punctuality calculations. The geolocation table contains 261,831 repeated full rows, and 58.70% of review records lack written comments. [Column profile](reports/tables/column_profile.csv) · [Date checks](reports/tables/02_date_checks.csv) · [Dates by status](reports/tables/03_dates_by_status.csv) · [14 flagged orders](reports/tables/03_delivery_exceptions.csv)

### Delivery speed and reliability

Customers received half of eligible orders within **10.22 days** of purchase and 90% within **23.10 days**. Of the 96,470 evaluated deliveries, 88,644 arrived early, 1,292 arrived on the promised calendar day and 6,534 arrived late. Among late orders alone, the median delay was **7 days** and the mean was **10.62 days**. Duration measures elapsed time since purchase. Lateness uses the difference between the actual and estimated calendar dates. [Duration percentiles](reports/tables/04_duration_stats.csv) · [Delivery outcomes](reports/tables/05_delivery_outcomes.csv) · [Delay among late orders](reports/tables/05_late_delay_stats.csv)



### Why November 2017 sales grew

| Delivered orders by purchase month | October 2017 | November 2017 | Change |
|:--|--:|--:|--:|
| Merchandise sales | R$ 648,247.65 | R$ 987,765.37 | +52.37% |
| Orders | 4,478 | 7,289 | +62.77% |
| Average order value | R$ 144.76 | R$ 135.51 | −6.39% |
| Items per order | 1.1644 | 1.1627 | −0.14% |
| Average selling price per item | R$ 124.33 | R$ 116.55 | −6.26% |

The extra **2,811 orders** drove the highest sales month in the report. At October’s average order value, those additional orders would have added about R$ 406,928. The lower average value across November orders offset about R$ 67,410, leaving an observed gain of **R$ 339,517.72**. Basket size barely moved. Most of the fall in order value came from the lower price per item. Calculations use the underlying totals before rounding. [Monthly sales, order counts and growth](reports/tables/08_monthly_sales.csv)

![Monthly merchandise sales in BRL](assets/figures/09_plot_monthly_trends/total_sales.png)

![Sales growth decomposition: order volume and average order value](assets/figures/14_analyze_sales_drivers/sales_growth_waterfall.png)

Of the R$ 339,517.72 increase in sales, **R$ 335,841.68 (98.92%)** came from the change in sales to buyers in their first observed purchase month. Sales to returning buyers from earlier months contributed the remaining R$ 3,676.04. The number of buyers in their first observed purchase month increased from 4,328 to 7,060.

| Category | Additional sales | Share of net growth |
|:--|--:|--:|
| Bed, Bath & Table | R$ 41,949.93 | 12.36% |
| Health & Beauty | R$ 37,575.41 | 11.07% |
| Furniture & Decor | R$ 32,081.53 | 9.45% |
| Watches & Gifts | R$ 30,417.71 | 8.96% |
| Toys | R$ 29,286.84 | 8.63% |
| Computers & Accessories | R$ 27,666.94 | 8.15% |

These six categories contributed 58.6% of the net increase. São Paulo, Rio de Janeiro and Minas Gerais accounted for another breakdown of the same growth, contributing 69.3% when grouped by customer state. On November 24 alone, 1,147 orders generated R$ 149,916.58 in merchandise sales, around 15.2% of the month's total. The date coincides with Black Friday, although the data contain no campaign or discount records to isolate its impact.

[Growth by buyer type](reports/tables/14_growth_by_buyer_type.csv) · [Categories](reports/tables/14_growth_by_category.csv) · [States](reports/tables/14_growth_by_state.csv) · [Daily sales](reports/tables/14_daily_sales_comparison.csv) · [Growth by product](reports/tables/14_growth_by_product.csv)

The charts show January 2017 through August 2018. The CSV includes every month between the first and last observed delivered purchases, including months with zero qualifying orders. Growth is blank when the preceding month is missing or has zero sales. Boundary months can have incomplete coverage.

### October and November 2017 by product

The mean selling price per delivered item fell from **R$ 124.33 to R$ 116.55**. Of 920 product IDs sold in both months, 156 had a lower mean price, 121 a higher one, and 643 the same. These counts weight every product equally. The decomposition below weights each product by units sold.

| Contribution to the overall change | BRL per item |
|:--|--:|
| Restrict October to products also sold in November | −10.55 |
| Change in selling prices among the matched products | −1.31 |
| Change in unit shares among the matched products | −10.79 |
| Expand November to include products sold only in November | +14.87 |
| **Total change** | **−7.78** |

The comparison moves from October's full basket to the October matched basket, then to the November matched basket, and finally to November's full basket. Average unit shares and prices across both months split the matched change symmetrically. The net product mix contribution was **−R$ 6.47 (83.2% of the overall fall)** under this method. A product observed in only one month has no observed price in the other month. Changes in observed selling prices can also reflect different sellers.

![Contributions to the fall in average item price](assets/figures/13_compare_product_prices/price_change.png)

Within the 920 matched products alone, changes in unit shares account for about **89.2% of the R$ 12.10 decline** in average item price. Computers contributed approximately −R$ 6.16 per item to the matched mix effect, even though only two computer products were present in both months. Cool Stuff and Computers & Accessories also contributed to the decline. The result points to a different mix of products being purchased rather than widespread price reductions. The matched-only estimate and the full-basket estimate above use different denominators.

[Matched product effects](reports/tables/14_matched_product_price_mix.csv) · [Matched mix by category](reports/tables/14_matched_mix_by_category.csv)

### Customers, cities and product categories

**2,801 of 93,358 buyers** placed at least two delivered orders in the observation window. Buyers are counted using `customer_unique_id`. The highest-spending buyer spent **R$ 13,440 on one order**, illustrating why spend and repeat purchase are separate customer measures. Buyers who entered near the end of the dataset had less time to place another order. [Buyer KPIs](reports/tables/10_customer_kpis.csv) · [Top 10 buyers](reports/tables/10_top_customers.csv)

| City and state | Merchandise sales | Share of sales | Product category | Merchandise sales | Share of sales |
|:--|--:|--:|:--|--:|--:|
| São Paulo / SP | R$ 1,859,556.83 | 14.06% | Health & Beauty | R$ 1,233,131.72 | 9.33% |
| Rio de Janeiro / RJ | R$ 955,573.97 | 7.23% | Watches & Gifts | R$ 1,166,176.98 | 8.82% |
| Belo Horizonte / MG | R$ 346,039.04 | 2.62% | Bed, Bath & Table | R$ 1,023,434.76 | 7.74% |

São Paulo and Rio de Janeiro together accounted for **21.29% of merchandise sales**. Health & Beauty led categories by sales, while Bed, Bath & Table sold more units than either of the two categories above it. City totals use the buyer’s city and state. Category totals use each individual item’s category, so an order containing two categories can count toward both categories’ order counts. [Full city ranking](reports/tables/11_city_sales.csv) · [Full category ranking](reports/tables/12_category_sales.csv)

[City charts](assets/figures/11_rank_cities/) · [Category charts](assets/figures/12_rank_product_categories/)

### Seller performance and sales concentration

Of the 3,095 registered sellers, 2,970 had at least one delivered item. Seller sales are calculated from the items they sold, while delivery and review measures refer to the orders associated with each seller.

Four of the five highest-selling sellers had a late-delivery rate above the overall rate of 6.77%. The second-largest seller was an exception: R$ 217,940.44 in merchandise sales, with only 12 late orders out of 348 evaluated deliveries (3.45%). That is a useful comparison when reviewing performance among sellers of similar importance to the business.

![Seller sales against late-delivery rates](assets/figures/15_analyze_seller_performance/seller_sales_vs_late_delivery.png)

To avoid prioritizing sellers on the basis of just a few orders, the separate reliability ranking includes only the 627 sellers with at least 30 evaluated deliveries. Order-level delivery outcomes do not establish which seller or carrier caused a delay.

| Group | Active entities | Entities accounting for 80% of sales | Share of entities | Sales share of top 20% |
|:--|--:|--:|--:|--:|
| Sellers | 2,970 | 533 | 17.95% | 82.29% |
| Categories | 74 | 18 | 24.32% | 76.34% |
| Products | 32,216 | 8,352 | 25.93% | 74.82% |
| Buyers | 93,358 | 42,009 | 45.00% | 56.62% |

The 80/20 pattern is closest to the seller distribution. Sales are spread much more widely among buyers. Even among sellers, the ten largest account for only 13.27% of total merchandise sales, so the concentration is not confined to a handful of businesses.

![Cumulative merchandise sales by entity](assets/figures/16_analyze_sales_concentration/sales_concentration.png)

[Seller performance](reports/tables/15_seller_performance.csv) · [Reliability ranking](reports/tables/15_sellers_with_sufficient_volume.csv) · [Concentration summary](reports/tables/16_concentration_summary.csv)

### Customer segmentation (RFM)

The low repeat-purchase rate makes conventional frequency quintiles less useful here. Instead, buyers are grouped by recency, whether they have placed more than one delivered order, and historical merchandise spend. The snapshot is August 30, 2018, with a 90-day recency threshold and a high-spend threshold of R$ 154.7375 (approximately R$ 154.74).

| Segment | Buyers | Share of buyers | Share of sales |
|:--|--:|--:|--:|
| Inactive one-time | 55,305 | 59.24% | 29.38% |
| Inactive high-value one-time | 17,473 | 18.72% | 46.53% |
| Recent one-time | 13,591 | 14.56% | 7.27% |
| Recent high-value one-time | 4,188 | 4.49% | 11.32% |
| Inactive repeat | 2,190 | 2.35% | 4.26% |
| Recent high-value repeat | 381 | 0.41% | 1.08% |
| Recent repeat | 230 | 0.25% | 0.17% |

The most interesting segment is the **17,473 inactive high-value one-time buyers**. They account for R$ 6.15 million in historical merchandise sales, or 46.53% of the total, but have no observed second purchase and their last purchase falls outside the recent window. A separate group of 4,188 recent high-value one-time buyers offers an opportunity to test a second-purchase campaign while the initial purchase is still recent.

![Customer segments by buyer share and merchandise sales share](assets/figures/17_segment_customers_rfm/segment_customer_vs_sales_share.png)

These labels describe the observation window. They are not predictions of churn, future spend or customer lifetime value.

[Segment summary](reports/tables/17_rfm_segments.csv) · [Segmentation settings](reports/tables/17_rfm_settings.csv)

### Cohort retention and repeat purchases

The overall repeat-buyer rate of 3.00% gives customers who entered the dataset earlier more time to return. To make the comparison fairer, the cohort analysis uses purchases before August 1, 2018 (exclusive), and includes only buyers with enough follow-up time for the relevant 30-, 60- or 90-day window.

| Time after first observed purchase | Eligible buyers | Repeat buyers | Repeat rate |
|:--|--:|--:|--:|
| 30 days | 81,419 | 1,296 | 1.59% |
| 60 days | 75,563 | 1,521 | 2.01% |
| 90 days | 69,406 | 1,626 | 2.34% |

The eligible population changes across windows. These are not three cumulative measurements of an identical set of buyers.

![Monthly customer cohort retention](assets/figures/18_analyze_customer_cohorts/cohort_retention.png)

In the heatmap, month 0 is the first observed purchase month. Later columns show the share of the original cohort making a purchase in that month, rather than a cumulative repeat rate. Unobserved months are left blank instead of being treated as zero retention.

Despite the large increase in new buyers in November 2017, the 90-day repeat rate rose only from 2.24% for the October cohort to 2.32% for November. December's cohort returned at a rate of 1.72%. The November sales peak was therefore not accompanied by a comparably large improvement in observed repeat purchasing. Whether the customers bought elsewhere is outside the scope of this dataset.

[Cohort sizes](reports/tables/18_cohort_sizes.csv) · [Monthly retention](reports/tables/18_cohort_retention_pct.csv) · [Fixed-window rates](reports/tables/18_fixed_window_repeat_rates.csv) · [Observation coverage](reports/tables/18_cohort_coverage.csv)

### Payment behavior and reconciliation

Credit cards account for 78.46% of the R$ 15.42 million recorded in payment entries linked to delivered orders. Boleto accounts for 17.96%, vouchers 2.22% and debit cards 1.35%. These are shares of payment value, not mutually exclusive shares of orders: a customer may use more than one payment entry for the same order.

Orders with a maximum declared installment count of ten had an average merchandise value of R$ 375.44 (5,137 orders), compared with R$ 99.94 for one installment (46,814 orders). Larger purchases tend to be associated with longer installment plans, but the results do not show whether installment options encourage customers to spend more. Some installment groups above ten contain very few orders.

The payment check compares the total of payment entries per order with the sum of item prices and freight:

| Reconciliation outcome | Orders |
|:--|--:|
| Within tolerance | 96,202 |
| Paid above expected amount | 244 |
| Paid below expected amount | 31 |
| Missing payment record | 1 |

**99.71%** of delivered orders reconcile within the configured tolerance. The remaining 276 orders warrant further review; a difference alone is not evidence of a financial loss or fraud.

[Payment methods](reports/tables/19_payment_methods.csv) · [Installment behavior](reports/tables/19_installment_behavior.csv) · [Reconciliation summary](reports/tables/19_reconciliation_summary.csv) · [Exceptions](reports/tables/19_reconciliation_exceptions.csv)

### Delivery performance and customer satisfaction

Of the 96,478 delivered orders, 95,832 have a valid review score (99.33% coverage). The analysis keeps the latest valid review per order, yielding an average score of 4.16 out of 5. Scores of 1 and 2 are classified as negative reviews, representing 12.81% of reviewed delivered orders overall.

| Delivery outcome | Reviewed orders | Mean score | Negative reviews | Negative-review rate |
|:--|--:|--:|--:|--:|
| Early | 88,163 | 4.29 | 8,130 | 9.22% |
| On promised day | 1,280 | 4.03 | 159 | 12.42% |
| Late | 6,381 | 2.27 | 3,983 | 62.42% |
| Unknown | 8 | 4.50 | 1 | 12.50% |

![Negative-review rates by delivery outcome](assets/figures/20_analyze_customer_satisfaction/negative_reviews_by_delivery.png)

Late orders make up only 6.66% of reviewed deliveries but account for 32.45% of negative reviews. The median review score falls from 5 for deliveries on or before the promised day to 1 for late deliveries. This is a more useful indicator of the customer experience than the overall review average alone.

Among categories with at least 300 reviewed orders, Office Furniture has a negative-review rate of 21.95% and a median delivery time of 18.86 days. Bed, Bath & Table deserves attention for a different reason: it contributed the most to November's sales growth and is associated with 1,471 negative reviews across the full observation period. Category-level reviews refer to the whole order, not necessarily the individual product responsible for a complaint.

[Review KPIs](reports/tables/20_review_kpis.csv) · [Score distribution](reports/tables/20_review_score_distribution.csv) · [Delivery outcomes](reports/tables/20_reviews_by_delivery_outcome.csv) · [Category reviews](reports/tables/20_reviews_by_category.csv)

### Fulfillment bottlenecks

The order timestamps allow fulfillment time to be separated into approval, processing and transit. The following statistics are based on 95,082 delivered orders with complete, nonnegative intervals.

| Stage | Median days | Mean days | 90th percentile (days) |
|:--|--:|--:|--:|
| Order approval | 0.014 | 0.40 | 1.39 |
| Approval to carrier handoff | 1.85 | 2.85 | 6.02 |
| Carrier handoff to delivery | 7.11 | 9.36 | 18.95 |

Transit takes the most time, with a long upper tail. It is a sensible starting point for operational investigation, although the longest stage is not necessarily the cause of a missed delivery promise. The data checks found 1,350 negative processing intervals and 23 negative transit intervals; those records are excluded from the complete-stage comparison.

The November sales peak also coincided with a deterioration in punctuality. The late-delivery rate increased from **4.18% in October to 12.40% in November**. March 2018 was another difficult month, with 1,328 late orders out of 7,003 evaluated deliveries (18.96%).

| Seller state → buyer state | Evaluated order-route pairs | Late pairs | Late rate |
|:--|--:|--:|--:|
| SP → SP | 30,829 | 1,428 | 4.63% |
| SP → RJ | 8,188 | 1,152 | 14.07% |
| SP → MG | 7,469 | 393 | 5.26% |

The São Paulo to Rio de Janeiro route stands out because it combines a relatively high rate of late deliveries with a large number of affected orders. Both the rate and volume matter when choosing routes to investigate.

[Stage durations](reports/tables/21_fulfillment_stage_stats.csv) · [Timestamp quality](reports/tables/21_milestone_quality.csv) · [Monthly delivery performance](reports/tables/21_delivery_by_month.csv) · [Route performance](reports/tables/21_delivery_by_route.csv)

### Geography, distance and shipping costs

São Paulo accounts for 38.33% of merchandise sales by buyer state, followed by Rio de Janeiro (13.31%) and Minas Gerais (11.74%). Together they represent 63.38% of sales. On the seller side, São Paulo accounts for R$ 8.51 million in merchandise sales, about 64.36% of the total.

After filtering and grouping the geolocation records by postal prefix and state, 95,422 delivered orders (98.91%) have location information for every item. The order-level distance measure is the maximum estimated straight-line seller-to-buyer distance among its items. Freight is analyzed separately at item level.

| Distance band | Median delivery time | Late-delivery rate | Median item freight |
|:--|--:|--:|--:|
| 0–100 km | 5.09 days | 4.48% | R$ 9.34 |
| 100–500 km | 9.35 days | 6.13% | R$ 15.23 |
| 500–1,000 km | 12.14 days | 7.13% | R$ 17.74 |
| 1,000–2,000 km | 15.35 days | 9.50% | R$ 22.74 |
| Over 2,000 km | 18.24 days | 11.98% | R$ 28.85 |

![Estimated shipping distance and delivery duration](assets/figures/22_analyze_geographic_performance/distance_vs_delivery_time.png)

Longer distances are associated with longer delivery times, higher freight charges and higher late-delivery rates. The median delivery time in the longest distance band is more than three times that in the shortest band. These distances are approximations between postal-prefix locations, not actual road distances. Product characteristics and the available shipping services may also explain part of the observed differences.

[Buyer states](reports/tables/22_customer_state_performance.csv) · [Seller states](reports/tables/22_seller_state_performance.csv) · [Delivery by distance](reports/tables/22_distance_and_delivery.csv) · [Freight by distance](reports/tables/22_distance_and_freight.csv) · [Geolocation coverage](reports/tables/22_geolocation_coverage.csv)

### Statistical evidence

Five exploratory hypotheses were evaluated at a significance level of 0.05, with Holm correction for multiple testing. The analysis uses one row per order. The effect sizes are more informative here than significance alone, given the large sample sizes.

| Comparison | Test | Sample size | Effect size |
|:--|:--|--:|:--|
| Review scores and late delivery | Mann–Whitney U | 95,824 | Rank-biserial r = −0.638 |
| Negative reviews and late delivery | Chi-square | 95,824 | Cramér's V = 0.397 |
| Shipping distance and delivery time | Spearman | 95,414 | ρ = 0.541 |
| Delivery time across states | Kruskal–Wallis | 96,470 | ε² = 0.250 |
| Freight and merchandise value | Spearman | 96,478 | ρ = 0.470 |

All five null hypotheses were rejected after correction (adjusted p < 0.001). The CSV stores the very small p-values as zero at the available numerical precision; this should not be read as an exact probability of zero. The effect-size measures have different interpretations and should not be ranked against one another solely by their numerical values.

The negative-review rate for late deliveries is 62.42%, compared with 9.27% for deliveries on or before the promised day. The estimated difference is **53.15 percentage points** (95% confidence interval: 51.95–54.36 percentage points). It is both statistically significant and substantial in practical terms. Shipping distance also shows a positive monotonic relationship with delivery duration (Spearman ρ = 0.541).

These tests establish associations, not causal effects. Repeated customers or sellers can introduce dependence between order-level observations, and the reported interval does not account for such clustering. The state comparison is an omnibus test and does not identify which specific pairs of states differ.

[Hypothesis test results](reports/tables/23_hypothesis_test_results.csv) · [Review contingency table](reports/tables/23_lateness_review_contingency.csv) · [Statistical settings](reports/tables/23_statistical_settings.csv)

### Canceled and unavailable orders

Of all 99,441 orders, 96,478 (97.02%) have delivered status, 625 were canceled and 609 were unavailable. The remaining 1,729 have other non-delivered statuses. For this analysis, only canceled and unavailable orders are defined as unsuccessful, giving a rate of 1.24%.

| Purchase month | All orders | Unsuccessful orders | Unsuccessful rate |
|:--|--:|--:|--:|
| October 2017 | 4,631 | 84 | 1.81% |
| November 2017 | 7,544 | 121 | 1.60% |

November had more unsuccessful orders in absolute terms but a lower unsuccessful-order rate. The more pronounced operational problem during the sales peak was late delivery, rather than an increase in the share of canceled or unavailable orders.

Only 467 of the 1,234 unsuccessful orders have item values, totaling R$ 97,242.96. The other 767 lack those values. This amount is recorded merchandise value, not a complete measure of lost revenue. Cancellations are not equivalent to returns, and the source does not contain a complete history of refunds.

[Order statuses](reports/tables/24_order_status_summary.csv) · [Unsuccessful order KPIs](reports/tables/24_unsuccessful_order_kpis.csv) · [Monthly failures](reports/tables/24_failures_by_month.csv) · [Failures by category](reports/tables/24_failures_by_category.csv)

## Business recommendations

| Priority | Finding | Suggested action |
|:--|:--|:--|
| 1 | Late deliveries account for 32.45% of negative reviews. | Review late orders by seller, route and month. Track both late-order volume and punctuality when evaluating operational changes. |
| 2 | Only 2.34% of eligible buyers return within 90 days. | Test a second-purchase campaign with recent buyers and measure incremental repeat purchases against a control group over a fixed window. |
| 3 | Inactive high-value one-time buyers account for 46.53% of historical sales. | Test targeted reactivation offers before expanding them to the entire customer base. Monitor response and campaign cost. |
| 4 | November orders increased 62.77% while the late rate nearly tripled. | Use expected order and item volumes to plan seller and carrier capacity ahead of peak periods. |
| 5 | The SP → RJ route has a 14.07% late rate and 1,152 late order-route pairs. | Investigate service levels and handoff times on this route, then measure whether changes improve delivery reliability. |
| 6 | Product mix explains most of the decline in average item price. | Examine changes in product demand before adjusting prices. Obtain cost and margin data before making profitability decisions. |
| 7 | 276 delivered orders have payment reconciliation exceptions. | Review the exceptions against transaction records and establish a repeatable reconciliation process. |

The central finding is that acquiring more buyers was enough to drive a strong month of sales, but neither repeat purchasing nor delivery reliability improved at the same pace. A useful next business objective would be to sustain order growth while improving the experience that follows the purchase. The actions above are proposals to test, not measured interventions or guaranteed improvements.

## Definitions and limitations

- **Sales and AOV:** merchandise sales sum the item `price` for delivered orders. Average order value divides this total by the number of delivered orders. Freight, payment value and recorded unsuccessful-order value are kept separate from sales. The data do not establish net revenue, profit or margin.
- **Order grain:** order-level metrics use distinct `order_id` values. Payments are aggregated and reviews reduced to one valid score before joining. Seller, route and category reports can count an order in several groups; their order counts should not be summed to obtain the total number of orders.
- **Customer history:** buyers are identified with `customer_unique_id`. First purchase means the first observed qualifying purchase, not necessarily a customer's first-ever purchase. RFM inactivity and fixed-window repeat rates describe different time windows.
- **Delivery:** lateness means arrival after the promised calendar day, while duration is measured from timestamps. Missing delivery times and invalid intervals are excluded from the relevant calculations. Routes and seller outcomes are associations with whole orders, not individual shipment histories.
- **Geography and statistics:** postal-prefix distances approximate straight-line separation. Statistical tests are exploratory, with potential dependence among repeated buyers and sellers and unmeasured confounders.
- **Coverage:** the dataset describes historical Brazilian marketplace orders from 2016–2018. It does not contain complete marketing, cost, inventory, refund or customer activity outside the observed marketplace. Boundary months and small samples need particular care.

## Dataset

The **Brazilian E-Commerce Public Dataset by Olist** contains anonymized orders placed on Brazilian marketplaces between 2016 and 2018. Olist provides nine CSV files. Each describes a different part of a purchase. [Dataset on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · [Download the CSV archive](https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce)

| Table | What one row describes | Use in this analysis |
|:--|:--|:--|
| Orders | One order | Status, purchase time, delivery date and promised date |
| Customers | One order-linked customer record | Join on `customer_id`, then track buyers across orders with `customer_unique_id` |
| Order items | One item within an order | Identify an item by `order_id` and `order_item_id`. Sum `price` for merchandise sales |
| Order payments | One payment entry within an order | Analyze payment mix, installments and reconcile order totals |
| Order reviews | One recorded review entry | Analyze scores and their association with fulfillment |
| Products | One product | Map `product_id` to a category |
| Sellers | One seller | Analyze seller sales and order-level delivery performance |
| Geolocation | One location observation for a postal prefix | Deduplicate coordinates and estimate shipping distances |
| Category translations | One category name and its English translation | Label product category charts |

### Relationships available in the source data

```mermaid
flowchart TD
    O["Orders"] -->|"customer_id"| C["Customers"]
    O -->|"order_id"| I["Order items"]
    O -->|"order_id"| P["Payments"]
    O -->|"order_id"| R["Reviews"]
    I -->|"product_id"| PR["Products"]
    I -->|"seller_id"| S["Sellers"]
    PR -->|"category name"| T["Category translations"]
    C -->|"postal prefix + state"| G["Geolocation centers"]
    S -->|"postal prefix + state"| G
```

An order with two items and two payment entries produces four rows if both detail tables are joined directly on `order_id`. For order-level analysis, total each detail table separately before joining it to orders. Keep an item-level table for category rankings.

## Run locally

Use Python 3.11 or a compatible environment. Extract the nine source CSVs directly into `data/raw/`. Run the commands below from the repository root. The scripts also work from an IDE with the same Python environment.

```bash
python -m pip install pandas numpy matplotlib scipy
python scripts/01_inspect_data.py
```

Continue in the numbered order below. To reproduce all stages from a Windows PowerShell terminal:

```powershell
Get-ChildItem scripts -Filter "*.py" |
    Where-Object { $_.Name -match '^\d{2}_' } |
    Sort-Object Name | ForEach-Object {
    python $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Stage failed: $($_.Name)" }
}
```

Step 23 uses the geographic analysis from step 22. Run the scripts in order before comparing reports.

## Script guide

| Script | What to learn | Input stage | Result to inspect |
|:--|:--|:--|:--|
| [01_inspect_data.py](scripts/01_inspect_data.py) | Read nine CSVs, count missing values and exact duplicates | Raw files | [Table inventory](reports/tables/table_inventory.csv) · [Column profile](reports/tables/column_profile.csv) |
| [02_check_order_dates.py](scripts/02_check_order_dates.py) | Check order keys and distinguish missing dates from parsing errors | Raw orders | [Date checks](reports/tables/02_date_checks.csv) |
| [03_check_delivery_records.py](scripts/03_check_delivery_records.py) | Group missing dates by status and flag contradictory records | 02 | [Status counts](reports/tables/03_dates_by_status.csv) · [Flagged orders](reports/tables/03_delivery_exceptions.csv) |
| [04_measure_delivery_times.py](scripts/04_measure_delivery_times.py) | Subtract timestamps and interpret the median and percentiles | 02 | [Duration statistics](reports/tables/04_duration_stats.csv) |
| [05_compare_delivery_dates.py](scripts/05_compare_delivery_dates.py) | Compare calendar days and calculate delay severity among late orders | 04 | [Outcomes](reports/tables/05_delivery_outcomes.csv) · [Late orders only](reports/tables/05_late_delay_stats.csv) |
| [06_build_order_totals.py](scripts/06_build_order_totals.py) | Check item keys, group items and join totals to orders | 02 + raw items | [Join checks](reports/tables/06_item_join_checks.csv) |
| [07_calculate_sales_kpis.py](scripts/07_calculate_sales_kpis.py) | Define the sales population and calculate average order value | 06 | [Sales KPIs](reports/tables/07_sales_kpis.csv) |
| [08_analyze_monthly_sales.py](scripts/08_analyze_monthly_sales.py) | Group by purchase month, fill missing months and calculate growth | 07 | [Monthly table](reports/tables/08_monthly_sales.csv) |
| [09_plot_monthly_trends.py](scripts/09_plot_monthly_trends.py) | Read a summary table and plot sales, order count and average order value | 08 | [Monthly charts](assets/figures/09_plot_monthly_trends/) |
| [10_analyze_repeat_customers.py](scripts/10_analyze_repeat_customers.py) | Join customers and count distinct orders per buyer | 07 + raw customers | [Buyer KPIs](reports/tables/10_customer_kpis.csv) · [Top 10 customers](reports/tables/10_top_customers.csv) |
| [11_rank_cities.py](scripts/11_rank_cities.py) | Rank city and state pairs by merchandise sales | 10 | [City sales](reports/tables/11_city_sales.csv) |
| [12_rank_product_categories.py](scripts/12_rank_product_categories.py) | Join products and translations to delivered items, then reconcile category sales | 07 + raw items, products and translations | [Category sales](reports/tables/12_category_sales.csv) |
| [13_compare_product_prices.py](scripts/13_compare_product_prices.py) | Match product IDs across two months and separate price from unit mix | Raw orders and items | [Product comparison](reports/tables/13_product_price_comparison.csv) · [Contributions](reports/tables/13_price_effects.csv) |
| [14_analyze_sales_drivers.py](scripts/14_analyze_sales_drivers.py) | Decompose growth by order volume, AOV, buyer type, product and geography | Olist data | [Growth effects](reports/tables/14_sales_growth_effects.csv) · [Category growth](reports/tables/14_growth_by_category.csv) |
| [15_analyze_seller_performance.py](scripts/15_analyze_seller_performance.py) | Compare seller sales, delivery reliability and reviews | Olist data | [Seller performance](reports/tables/15_seller_performance.csv) |
| [16_analyze_sales_concentration.py](scripts/16_analyze_sales_concentration.py) | Measure cumulative sales concentration across entities | Olist data | [Concentration summary](reports/tables/16_concentration_summary.csv) |
| [17_segment_customers_rfm.py](scripts/17_segment_customers_rfm.py) | Segment buyers by recency, frequency and merchandise spend | Olist data | [RFM segments](reports/tables/17_rfm_segments.csv) |
| [18_analyze_customer_cohorts.py](scripts/18_analyze_customer_cohorts.py) | Compare monthly cohorts and fixed-window repeat rates | Olist data | [Retention](reports/tables/18_cohort_retention_pct.csv) · [Repeat rates](reports/tables/18_fixed_window_repeat_rates.csv) |
| [19_analyze_payment_behavior.py](scripts/19_analyze_payment_behavior.py) | Analyze payment methods, installments and reconciliation | Olist data | [Payment methods](reports/tables/19_payment_methods.csv) · [Reconciliation](reports/tables/19_reconciliation_summary.csv) |
| [20_analyze_customer_satisfaction.py](scripts/20_analyze_customer_satisfaction.py) | Compare review scores by delivery outcome and category | Olist data | [Review KPIs](reports/tables/20_review_kpis.csv) · [Reviews by delivery](reports/tables/20_reviews_by_delivery_outcome.csv) |
| [21_analyze_logistics_performance.py](scripts/21_analyze_logistics_performance.py) | Separate fulfillment intervals and compare route performance | Olist data | [Stage durations](reports/tables/21_fulfillment_stage_stats.csv) · [Routes](reports/tables/21_delivery_by_route.csv) |
| [22_analyze_geographic_performance.py](scripts/22_analyze_geographic_performance.py) | Estimate shipping distances and examine state performance | Olist data | [Distance and delivery](reports/tables/22_distance_and_delivery.csv) · [Coverage](reports/tables/22_geolocation_coverage.csv) |
| [23_evaluate_statistical_hypotheses.py](scripts/23_evaluate_statistical_hypotheses.py) | Test associations, report effect sizes and adjust for multiple comparisons | Olist data + 22 | [Statistical results](reports/tables/23_hypothesis_test_results.csv) |
| [24_analyze_unsuccessful_orders.py](scripts/24_analyze_unsuccessful_orders.py) | Compare canceled and unavailable orders across groups | Olist data | [Unsuccessful order KPIs](reports/tables/24_unsuccessful_order_kpis.csv) |

## Repository structure

| Folder | Contents |
|:--|:--|
| `data/raw/` | The nine original Olist CSVs, downloaded separately |
| `data/processed/` | Intermediate order, delivery and customer tables generated locally |
| `scripts/` | 24 numbered analysis scripts and shared utilities for paths, data preparation and charts |
| `reports/tables/` | Small CSV reports. Numbered reports are grouped by analysis stage |
| `assets/figures/` | Exported charts grouped by the script that produced them |
