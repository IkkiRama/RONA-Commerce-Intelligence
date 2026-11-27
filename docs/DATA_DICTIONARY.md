# RONA Warehouse Data Dictionary (`docs/DATA_DICTIONARY.md`)

## Star Schema & Analytical Grains

### Dimensions
- **`dim_dataset`** (`dataset_id` PK): Dataset registry metadata, provenance mode (`empirical` | `synthetic`), license, currency, min/max dates, capability flags (`supports_events`, `supports_uplift`, `supports_reviews`, `supports_delivery`, `supports_inventory`, `supports_margins`), checksum, last sync timestamp.
- **`dim_customer`** (`(dataset_id, customer_key)` PK): Pseudonymous buyer entity (`pseudo_id`, never raw PII), city, state, region, country, `first_order_date`, `acquisition_channel`, `is_synthetic`.
- **`dim_product`** (`(dataset_id, product_key)` PK): `sku_code`, `product_name`, `category_name`, `subcategory_name`, `unit_cost` (nullable when unavailable), `list_price`, `weight_g`.
- **`dim_seller`** (`(dataset_id, seller_key)` PK): Pseudonymous seller entity, city, state, country.
- **`dim_location`** (`(dataset_id, location_key)` PK): Aggregated state/country geography (`city`, `state`, `region`, `country`, `lat`, `lon`).
- **`dim_date`** (`date_key` PK): Calendar dimension (`year`, `quarter`, `month`, `month_name`, `week_of_year`, `day_of_week`, `is_weekend`).
- **`dim_channel`** (`(dataset_id, channel_key)` PK): Acquisition / marketing channel (`channel_name`, `channel_group`).

### Fact Tables (Strict Grain Separation)
1. **`fact_orders`** — **Grain**: 1 row per `(dataset_id, order_id)`.
   - `items_gross_amount`: Sum of non-cancelled line-item merchandise amounts.
   - `freight_amount`: Shipping charge paid by customer.
   - `net_merchandise_value`: Merchandise value excluding cancellations/returns (`items_gross_amount - discount_amount`). **Never equated with marketplace platform revenue.**
   - `platform_revenue_amount`, `cogs_amount`, `contribution_margin_amount`: `NULL` unless empirically available or explicitly provided in `synthetic_commerce`.
   - `is_anonymous_customer`: `TRUE` when buyer ID is absent in source (e.g. UCI guest checkouts); included in company GMV, excluded from customer-grain RFM/CLV.
2. **`fact_order_items`** — **Grain**: 1 row per `(dataset_id, order_id, line_number)`.
3. **`fact_payments`** — **Grain**: 1 row per `(dataset_id, order_id, payment_seq)`. Aggregated per order before joining `fact_orders`.
4. **`fact_shipments`** — **Grain**: 1 row per `(dataset_id, order_id)`. Holds `carrier_days`, `total_delivery_days`, `delay_days`, `is_late`.
5. **`fact_reviews`** — **Grain**: 1 row per `(dataset_id, review_id)`. Holds `rating`, `review_text`, `language_code`.
6. **`fact_sessions`** & **`fact_events`** — Event/session grain (`session_start`, `view_item`, `add_to_cart`, `begin_checkout`, `purchase`).
7. **`fact_campaigns`** & **`fact_experiments`** — Daily campaign spend & randomized experiment/uplift observations.
8. **`fact_inventory`** — **Grain**: 1 row per `(dataset_id, product_key, snapshot_date)`.

## Semantic KPI Definitions
- **GMV (Gross Merchandise Value)**: `SUM(items_gross_amount + freight_amount)` on valid non-cancelled orders.
- **Net Order Value (Merchandise)**: `SUM(net_merchandise_value)` on valid non-cancelled orders.
- **AOV (Average Order Value)**: `GMV / COUNT(DISTINCT order_id)` for valid orders.
- **Repeat Purchase Rate**: `COUNT(customers with >= 2 valid orders) / COUNT(customers with >= 1 valid order)` (computed exclusively where `is_anonymous_customer = FALSE`).
- **Delivery Punctuality Rate**: `COUNT(delivered_at <= estimated_delivery_at) / COUNT(delivered orders with valid timestamps)`.
