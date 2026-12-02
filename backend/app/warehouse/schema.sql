-- RONA Analytical Warehouse Star Schema (DuckDB)
-- Every business table is partitioned by dataset_id so unrelated datasets never mix.

CREATE TABLE IF NOT EXISTS dim_dataset (
    dataset_id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    source_type VARCHAR NOT NULL,
    provenance_mode VARCHAR NOT NULL,
    license VARCHAR NOT NULL,
    currency VARCHAR,
    min_date DATE,
    max_date DATE,
    supports_events BOOLEAN DEFAULT FALSE,
    supports_uplift BOOLEAN DEFAULT FALSE,
    supports_reviews BOOLEAN DEFAULT FALSE,
    supports_delivery BOOLEAN DEFAULT FALSE,
    supports_inventory BOOLEAN DEFAULT FALSE,
    supports_margins BOOLEAN DEFAULT FALSE,
    row_summary_json VARCHAR DEFAULT '{}',
    synced_at TIMESTAMP,
    checksum VARCHAR,
    status VARCHAR DEFAULT 'ready'
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key DATE PRIMARY KEY,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR NOT NULL,
    week_of_year INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_customer (
    dataset_id VARCHAR NOT NULL,
    customer_key VARCHAR NOT NULL,
    pseudo_id VARCHAR NOT NULL,
    region VARCHAR,
    state VARCHAR,
    city VARCHAR,
    country VARCHAR,
    first_order_date DATE,
    acquisition_channel VARCHAR,
    is_synthetic BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (dataset_id, customer_key)
);

CREATE TABLE IF NOT EXISTS dim_product (
    dataset_id VARCHAR NOT NULL,
    product_key VARCHAR NOT NULL,
    sku_code VARCHAR NOT NULL,
    product_name VARCHAR NOT NULL,
    category_name VARCHAR,
    subcategory_name VARCHAR,
    unit_cost DOUBLE,
    list_price DOUBLE,
    weight_g DOUBLE,
    PRIMARY KEY (dataset_id, product_key)
);

CREATE TABLE IF NOT EXISTS dim_seller (
    dataset_id VARCHAR NOT NULL,
    seller_key VARCHAR NOT NULL,
    seller_pseudo_name VARCHAR NOT NULL,
    city VARCHAR,
    state VARCHAR,
    country VARCHAR,
    PRIMARY KEY (dataset_id, seller_key)
);

CREATE TABLE IF NOT EXISTS dim_location (
    dataset_id VARCHAR NOT NULL,
    location_key VARCHAR NOT NULL,
    city VARCHAR,
    state VARCHAR,
    region VARCHAR,
    country VARCHAR,
    lat DOUBLE,
    lon DOUBLE,
    PRIMARY KEY (dataset_id, location_key)
);

CREATE TABLE IF NOT EXISTS dim_channel (
    dataset_id VARCHAR NOT NULL,
    channel_key VARCHAR NOT NULL,
    channel_name VARCHAR NOT NULL,
    channel_group VARCHAR NOT NULL,
    PRIMARY KEY (dataset_id, channel_key)
);

-- Grain: 1 row per (dataset_id, order_id)
CREATE TABLE IF NOT EXISTS fact_orders (
    dataset_id VARCHAR NOT NULL,
    order_id VARCHAR NOT NULL,
    customer_key VARCHAR,
    channel_key VARCHAR,
    location_key VARCHAR,
    order_status VARCHAR NOT NULL,
    ordered_at TIMESTAMP NOT NULL,
    approved_at TIMESTAMP,
    shipped_at TIMESTAMP,
    delivered_at TIMESTAMP,
    estimated_delivery_at TIMESTAMP,
    item_count INTEGER NOT NULL,
    distinct_sku_count INTEGER NOT NULL,
    items_gross_amount DOUBLE NOT NULL,
    discount_amount DOUBLE DEFAULT 0.0,
    freight_amount DOUBLE DEFAULT 0.0,
    net_merchandise_value DOUBLE NOT NULL,
    cogs_amount DOUBLE,
    platform_revenue_amount DOUBLE,
    contribution_margin_amount DOUBLE,
    is_cancelled BOOLEAN DEFAULT FALSE,
    is_returned BOOLEAN DEFAULT FALSE,
    is_anonymous_customer BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (dataset_id, order_id)
);

-- Grain: 1 row per (dataset_id, order_id, line_number)
CREATE TABLE IF NOT EXISTS fact_order_items (
    dataset_id VARCHAR NOT NULL,
    order_id VARCHAR NOT NULL,
    line_number INTEGER NOT NULL,
    product_key VARCHAR NOT NULL,
    seller_key VARCHAR,
    quantity INTEGER NOT NULL,
    unit_price DOUBLE NOT NULL,
    gross_amount DOUBLE NOT NULL,
    discount_amount DOUBLE DEFAULT 0.0,
    freight_amount DOUBLE DEFAULT 0.0,
    unit_cost DOUBLE,
    is_cancelled BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (dataset_id, order_id, line_number)
);

-- Grain: 1 row per (dataset_id, order_id, payment_seq)
CREATE TABLE IF NOT EXISTS fact_payments (
    dataset_id VARCHAR NOT NULL,
    order_id VARCHAR NOT NULL,
    payment_seq INTEGER NOT NULL,
    payment_type VARCHAR NOT NULL,
    installments INTEGER DEFAULT 1,
    payment_value DOUBLE NOT NULL,
    PRIMARY KEY (dataset_id, order_id, payment_seq)
);

-- Grain: 1 row per (dataset_id, order_id)
CREATE TABLE IF NOT EXISTS fact_shipments (
    dataset_id VARCHAR NOT NULL,
    order_id VARCHAR NOT NULL,
    seller_key VARCHAR,
    carrier_days DOUBLE,
    total_delivery_days DOUBLE,
    delay_days DOUBLE,
    is_late BOOLEAN,
    origin_state VARCHAR,
    dest_state VARCHAR,
    freight_value DOUBLE DEFAULT 0.0,
    PRIMARY KEY (dataset_id, order_id)
);

-- Grain: 1 row per (dataset_id, review_id)
CREATE TABLE IF NOT EXISTS fact_reviews (
    dataset_id VARCHAR NOT NULL,
    review_id VARCHAR NOT NULL,
    order_id VARCHAR,
    customer_key VARCHAR,
    product_key VARCHAR,
    seller_key VARCHAR,
    rating INTEGER NOT NULL,
    review_title VARCHAR,
    review_text VARCHAR,
    language_code VARCHAR DEFAULT 'en',
    created_at TIMESTAMP,
    PRIMARY KEY (dataset_id, review_id)
);

-- Grain: 1 row per (dataset_id, session_id)
CREATE TABLE IF NOT EXISTS fact_sessions (
    dataset_id VARCHAR NOT NULL,
    session_id VARCHAR NOT NULL,
    customer_key VARCHAR,
    channel_key VARCHAR,
    device_category VARCHAR,
    country VARCHAR,
    started_at TIMESTAMP NOT NULL,
    duration_seconds DOUBLE DEFAULT 0.0,
    converted BOOLEAN DEFAULT FALSE,
    PRIMARY KEY (dataset_id, session_id)
);

-- Grain: 1 row per (dataset_id, event_id)
CREATE TABLE IF NOT EXISTS fact_events (
    dataset_id VARCHAR NOT NULL,
    event_id VARCHAR NOT NULL,
    session_id VARCHAR NOT NULL,
    customer_key VARCHAR,
    product_key VARCHAR,
    event_name VARCHAR NOT NULL,
    event_ts TIMESTAMP NOT NULL,
    event_value DOUBLE DEFAULT 0.0,
    PRIMARY KEY (dataset_id, event_id)
);

-- Grain: 1 row per (dataset_id, campaign_id, campaign_date)
CREATE TABLE IF NOT EXISTS fact_campaigns (
    dataset_id VARCHAR NOT NULL,
    campaign_id VARCHAR NOT NULL,
    campaign_name VARCHAR NOT NULL,
    channel_key VARCHAR NOT NULL,
    campaign_date DATE NOT NULL,
    impressions INTEGER NOT NULL,
    clicks INTEGER NOT NULL,
    spend DOUBLE NOT NULL,
    attributed_orders INTEGER NOT NULL,
    attributed_gmv DOUBLE NOT NULL,
    PRIMARY KEY (dataset_id, campaign_id, campaign_date)
);

-- Grain: 1 row per (dataset_id, experiment_id, unit_id)
CREATE TABLE IF NOT EXISTS fact_experiments (
    dataset_id VARCHAR NOT NULL,
    experiment_id VARCHAR NOT NULL,
    experiment_name VARCHAR NOT NULL,
    unit_id VARCHAR NOT NULL,
    variant VARCHAR NOT NULL,
    treatment INTEGER NOT NULL,
    exposure INTEGER DEFAULT 1,
    pre_covariate_x DOUBLE DEFAULT 0.0,
    f0 DOUBLE,
    f1 DOUBLE,
    f2 DOUBLE,
    f3 DOUBLE,
    visit INTEGER DEFAULT 0,
    conversion INTEGER DEFAULT 0,
    revenue DOUBLE DEFAULT 0.0,
    cost DOUBLE DEFAULT 0.0,
    assigned_at TIMESTAMP,
    PRIMARY KEY (dataset_id, experiment_id, unit_id)
);

-- Grain: 1 row per (dataset_id, product_key, snapshot_date)
CREATE TABLE IF NOT EXISTS fact_inventory (
    dataset_id VARCHAR NOT NULL,
    product_key VARCHAR NOT NULL,
    snapshot_date DATE NOT NULL,
    on_hand_qty INTEGER NOT NULL,
    reserved_qty INTEGER DEFAULT 0,
    reorder_point INTEGER NOT NULL,
    safety_stock INTEGER NOT NULL,
    lead_time_days DOUBLE NOT NULL,
    unit_cost DOUBLE NOT NULL,
    PRIMARY KEY (dataset_id, product_key, snapshot_date)
);

-- Governance, Sync, Models, Experiments & Saved Workspace State
CREATE TABLE IF NOT EXISTS sync_jobs (
    job_id VARCHAR PRIMARY KEY,
    dataset_scope VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    current_step INTEGER DEFAULT 0,
    total_steps INTEGER DEFAULT 11,
    started_at TIMESTAMP NOT NULL,
    finished_at TIMESTAMP,
    backup_path VARCHAR,
    summary_json VARCHAR DEFAULT '{}',
    error_message VARCHAR
);

CREATE TABLE IF NOT EXISTS sync_job_steps (
    job_id VARCHAR NOT NULL,
    step_number INTEGER NOT NULL,
    step_name VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    detail VARCHAR,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    PRIMARY KEY (job_id, step_number)
);

CREATE TABLE IF NOT EXISTS model_registry (
    model_id VARCHAR PRIMARY KEY,
    dataset_id VARCHAR NOT NULL,
    task_type VARCHAR NOT NULL,
    algorithm VARCHAR NOT NULL,
    version VARCHAR NOT NULL,
    is_champion BOOLEAN DEFAULT FALSE,
    cutoff_date DATE,
    horizon_days INTEGER,
    metrics_json VARCHAR NOT NULL,
    params_json VARCHAR NOT NULL,
    feature_names_json VARCHAR NOT NULL,
    limitations VARCHAR NOT NULL,
    artifact_path VARCHAR,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS saved_audiences (
    audience_id VARCHAR PRIMARY KEY,
    dataset_id VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    rules_json VARCHAR NOT NULL,
    estimated_size INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS saved_experiments (
    experiment_id VARCHAR PRIMARY KEY,
    dataset_id VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    hypothesis VARCHAR NOT NULL,
    primary_metric VARCHAR NOT NULL,
    guardrail_metric VARCHAR,
    config_json VARCHAR NOT NULL,
    result_json VARCHAR NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS workspace_favorites (
    favorite_id VARCHAR PRIMARY KEY,
    item_type VARCHAR NOT NULL,
    title VARCHAR NOT NULL,
    route VARCHAR NOT NULL,
    payload_json VARCHAR DEFAULT '{}',
    note VARCHAR DEFAULT '',
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS api_connectors (
    connector_id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    connector_type VARCHAR NOT NULL,
    endpoint_url VARCHAR,
    auth_configured BOOLEAN DEFAULT FALSE,
    status VARCHAR DEFAULT 'idle',
    last_checked_at TIMESTAMP,
    last_latency_ms INTEGER,
    consecutive_failures INTEGER DEFAULT 0,
    circuit_open BOOLEAN DEFAULT FALSE,
    notes VARCHAR
);

CREATE TABLE IF NOT EXISTS webhook_events (
    event_id VARCHAR PRIMARY KEY,
    source VARCHAR NOT NULL,
    event_type VARCHAR NOT NULL,
    dataset_id VARCHAR DEFAULT 'external_webhook',
    signature_valid BOOLEAN NOT NULL,
    payload_hash VARCHAR NOT NULL,
    payload_preview VARCHAR DEFAULT '{}',
    received_at TIMESTAMP NOT NULL,
    status VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS scheduler_configs (
    schedule_id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    dataset_scope VARCHAR NOT NULL,
    interval_hours INTEGER NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    last_run_at TIMESTAMP,
    next_run_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL
);
