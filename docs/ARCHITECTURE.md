# RONA Architecture (`docs/ARCHITECTURE.md`)

## System Overview (Modular Monolith)

```mermaid
flowchart LR
  Sources["Public & Authorized Sources\n(UCI, Olist, GA4, Criteo, CSV, Synthetic)"] --> Connectors["backend/app/warehouse/connectors/"]
  Connectors --> Validator["Pandera & SQL Integrity Checks"]
  Validator --> Sync["11-Step Sync Engine\n(Mutex + Backup + Rollback)"]
  Sync --> DuckDB[("DuckDB Star Schema\n(data/warehouse/rona.duckdb)")]
  DuckDB --> FeatureStore["Point-in-Time Feature Store"]
  DuckDB --> Services["Domain Analytics & ML Services\n(BI, RFM, Churn, CLV, RecSys, A/B, Uplift, Ops, NLP)"]
  FeatureStore --> Services
  Services --> FastAPI["FastAPI REST API\n(/api/v1/* + ProvenanceEnvelope)"]
  FastAPI --> NextJS["Next.js App Router + TypeScript\n(Editorial Landing + 7-Group Workspace)"]
  DuckDB --> PowerBI["Reproducible Power BI Package\n(bi/powerbi/)"]
```

## Key Architectural Decisions
1. **Modular Monolith**: Single FastAPI backend (`backend/app/`) serving JSON contracts to a Next.js App Router frontend (`frontend/src/`), backed by an embedded DuckDB analytical warehouse (`data/warehouse/rona.duckdb`) and cached Parquet/JSON model artifacts. No unnecessary microservices, paid LLM APIs, or mandatory GPUs.
2. **Dataset Partitioning (`dataset_id`)**: Every dimension and fact table carries `dataset_id` so multiple empirical and synthetic datasets coexist cleanly in one schema without ever commingling businesses.
3. **Mandatory `ProvenanceEnvelope`**: Every analytical endpoint returns:
   - `dataset_id`, `dataset_name`, `provenance_mode` (`empirical` | `synthetic` | `simulated` | `experimental` | `stale` | `unavailable`)
   - `date_range` (`min_date`, `max_date`)
   - `analytical_grain`, `sample_size`, `currency`
   - `methodology_note`, `warnings[]`, `generated_at`
   - `data` payload
4. **Separate Fact Grains**: `fact_orders` (order grain), `fact_order_items` (line grain), `fact_payments` (payment sequence grain), `fact_shipments` (order shipment grain), and `fact_reviews` (review grain) are stored separately and pre-aggregated prior to joins.
5. **Security Boundaries**:
   - Read-only SQL Workspace uses a separate `duckdb.connect(..., read_only=True)` handle, strict single-statement `SELECT`/`WITH` validation, file-function blocklist, row cap (`LIMIT 1000`), and timeout.
   - Protected Admin operations (`POST /api/v1/sync/*`, model promotion/rollback, API credential management, synthetic regeneration) require `X-RONA-Admin-Token` when configured.
