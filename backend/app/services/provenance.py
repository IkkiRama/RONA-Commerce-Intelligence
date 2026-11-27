from __future__ import annotations

from typing import Any
from app.schemas import DateRangeMeta, ProvenanceEnvelope, ProvenanceMode
from app.warehouse.db import get_dataset_meta


def build_envelope(
    dataset_id: str,
    *,
    analytical_grain: str,
    sample_size: int,
    methodology_note: str,
    data: Any,
    warnings: list[str] | None = None,
    override_provenance: ProvenanceMode | None = None,
) -> ProvenanceEnvelope:
    meta = get_dataset_meta(dataset_id)
    if not meta:
        return ProvenanceEnvelope(
            dataset_id=dataset_id,
            dataset_name=dataset_id,
            provenance_mode="unavailable",
            date_range=DateRangeMeta(min_date=None, max_date=None),
            analytical_grain=analytical_grain,
            sample_size=0,
            currency=None,
            methodology_note=methodology_note,
            warnings=["Dataset is not yet synced into the analytical warehouse."] + (warnings or []),
            data=data,
        )

    prov: ProvenanceMode = override_provenance or meta["provenance_mode"]  # type: ignore[assignment]
    min_d = meta["min_date"].isoformat() if hasattr(meta["min_date"], "isoformat") else meta["min_date"]
    max_d = meta["max_date"].isoformat() if hasattr(meta["max_date"], "isoformat") else meta["max_date"]
    return ProvenanceEnvelope(
        dataset_id=dataset_id,
        dataset_name=meta["name"],
        provenance_mode=prov,
        date_range=DateRangeMeta(min_date=min_d, max_date=max_d),
        analytical_grain=analytical_grain,
        sample_size=sample_size,
        currency=meta.get("currency"),
        methodology_note=methodology_note,
        warnings=warnings or [],
        data=data,
    )
