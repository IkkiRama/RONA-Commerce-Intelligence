from __future__ import annotations

import argparse
import json

from app.warehouse.sync_engine import run_sync_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="RONA Warehouse Bootstrap & Sync")
    parser.add_argument("--scope", default="all", help="Comma-separated dataset IDs or 'all'")
    parser.add_argument("--force", action="store_true", help="Force re-download cached archives")
    args = parser.parse_args()

    summary = run_sync_pipeline(dataset_scope=args.scope, force_download=args.force)
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
