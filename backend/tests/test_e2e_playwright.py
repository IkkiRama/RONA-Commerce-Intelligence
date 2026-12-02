from __future__ import annotations

import os
import pytest
from playwright.sync_api import sync_playwright

BASE_URL = os.environ.get("RONA_E2E_BASE_URL", "http://localhost:3000")


@pytest.mark.skipif(
    os.environ.get("RONA_RUN_E2E") != "1",
    reason="Set RONA_RUN_E2E=1 with live servers on :3000 and :8000",
)
def test_rona_end_to_end_ui_flows() -> None:
    page_errors: list[str] = []
    api_failures: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: api_failures.append(f"{resp.status} {resp.url}")
            if "/api/v1/" in resp.url and resp.status >= 500
            else None,
        )

        # 1. Landing page EN -> ID -> EN toggle
        page.goto(BASE_URL, wait_until="networkidle")
        page.get_by_text("Behind every purchase", exact=False).wait_for(timeout=15000)

        page.get_by_label("Toggle language").click()
        page.get_by_text("Di balik setiap transaksi", exact=False).wait_for(timeout=10000)

        page.get_by_label("Toggle language").click()
        page.get_by_text("Behind every purchase", exact=False).wait_for(timeout=10000)

        # 2. Workspace Overview + Theme Dark toggle
        page.goto(f"{BASE_URL}/workspace", wait_until="networkidle")
        page.wait_for_selector("header select#rona-ds-switch", timeout=15000)
        had_dark = page.evaluate("document.documentElement.classList.contains('dark')")
        page.get_by_label("Toggle theme").click()
        toggled_dark = page.evaluate("document.documentElement.classList.contains('dark')")
        assert toggled_dark != had_dark
        page.get_by_label("Toggle theme").click()

        # 3. SQL Workspace execute read-only query
        page.goto(f"{BASE_URL}/workspace/data/sql", wait_until="networkidle")
        page.get_by_role("button", name="Execute Query").click()
        page.wait_for_selector("table tbody tr", timeout=15000)
        row_count = page.locator("table tbody tr").count()
        assert row_count >= 1

        # 4. Sync Center governance panels
        page.goto(f"{BASE_URL}/workspace/system/sync", wait_until="networkidle")
        page.get_by_text("Warehouse Snapshot Backups", exact=False).wait_for(timeout=15000)
        page.get_by_text("Persistent Sync Schedules", exact=False).wait_for(timeout=10000)
        page.get_by_text("Verified Commerce Webhooks", exact=False).wait_for(timeout=10000)

        # 5. Model Lab candidate training UI
        page.goto(f"{BASE_URL}/workspace/data/models", wait_until="networkidle")
        page.get_by_role("button", name="Train Candidate").wait_for(timeout=15000)

        browser.close()

    assert page_errors == [], f"Uncaught page errors: {page_errors}"
    assert api_failures == [], f"Backend 5xx API failures: {api_failures}"
