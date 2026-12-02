from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("RONA_E2E_BASE_URL", "http://localhost:3000")
OUT_DIR = Path(__file__).resolve().parents[1] / "docs" / "screenshots"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    captures = [
        {
            "filename": "landing_editorial_light.png",
            "url": f"{BASE_URL}/",
            "wait_text": "Behind every purchase",
            "extra_wait_ms": 800,
        },
        {
            "filename": "executive_overview_uci.png",
            "url": f"{BASE_URL}/workspace?dataset=uci_retail_ii",
            "wait_text": "EMPIRICAL",
            "extra_wait_ms": 1400,
        },
        {
            "filename": "customer_segmentation_rfm.png",
            "url": f"{BASE_URL}/workspace/customers/segments?dataset=uci_retail_ii",
            "wait_text": "RFM",
            "extra_wait_ms": 1600,
        },
        {
            "filename": "olist_geography_map.png",
            "url": f"{BASE_URL}/workspace/ops/geography?dataset=olist_brazil",
            "wait_text": "Interactive MapLibre GL Regional Bubble Map",
            "extra_wait_ms": 2000,
        },
        {
            "filename": "model_lab_registry.png",
            "url": f"{BASE_URL}/workspace/data/models?dataset=uci_retail_ii",
            "wait_text": "Model Lab",
            "extra_wait_ms": 1200,
        },
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            color_scheme="light",
        )
        page = context.new_page()

        # Guarantee light theme in localStorage before capturing
        page.goto(BASE_URL, wait_until="domcontentloaded")
        page.evaluate("localStorage.setItem('rona_theme', 'light'); localStorage.setItem('rona_lang', 'en');")

        for item in captures:
            page.goto(item["url"], wait_until="networkidle")
            page.get_by_text(item["wait_text"], exact=False).first.wait_for(timeout=20000)
            page.wait_for_timeout(item["extra_wait_ms"])
            out_path = OUT_DIR / item["filename"]
            page.screenshot(path=str(out_path), full_page=False)
            print(f"[Screenshot] Saved {out_path} ({out_path.stat().st_size:,} bytes)", flush=True)

        browser.close()


if __name__ == "__main__":
    main()
