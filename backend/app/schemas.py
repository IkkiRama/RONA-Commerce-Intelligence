from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field

ProvenanceMode = Literal[
    "empirical",
    "synthetic",
    "simulated",
    "experimental",
    "stale",
    "unavailable",
]


class DateRangeMeta(BaseModel):
    min_date: str | None = None
    max_date: str | None = None


class ProvenanceEnvelope(BaseModel):
    dataset_id: str
    dataset_name: str
    provenance_mode: ProvenanceMode
    date_range: DateRangeMeta
    analytical_grain: str
    sample_size: int
    currency: str | None = None
    methodology_note: str
    warnings: list[str] = Field(default_factory=list)
    generated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    data: Any


class DatasetSummary(BaseModel):
    dataset_id: str
    name: str
    source_type: str
    provenance_mode: ProvenanceMode
    license: str
    currency: str | None = None
    min_date: str | None = None
    max_date: str | None = None
    supports_events: bool = False
    supports_uplift: bool = False
    supports_reviews: bool = False
    supports_delivery: bool = False
    supports_inventory: bool = False
    supports_margins: bool = False
    row_summary: dict[str, Any] = Field(default_factory=dict)
    synced_at: str | None = None
    checksum: str | None = None
    status: str = "ready"
