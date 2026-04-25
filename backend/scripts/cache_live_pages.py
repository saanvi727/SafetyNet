"""Demo-day insurance: snapshot the live NY gov landing pages locally.

Run this once before the demo:
    cd backend
    python scripts/cache_live_pages.py

Then if the live sites flake on demo day, set USE_CACHED_PAGES=true in .env and
the Playwright flows will replay these snapshots instead of hitting the network.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from playwright.async_api import async_playwright

OUT_DIR = Path(__file__).parent.parent / "playwright_flows" / "cached_pages"

PAGES = {
    "ny_ui_landing.html": "https://unemployment.labor.ny.gov/",
    "mybenefits_landing.html": "https://mybenefits.ny.gov/",
    "nysoh_landing.html": "https://nystateofhealth.ny.gov/",
}


async def cache_one(name: str, url: str, browser) -> None:
    out = OUT_DIR / name
    page = await browser.new_page()
    try:
        print(f"  fetching {url} ...", end=" ", flush=True)
        await page.goto(url, wait_until="networkidle", timeout=30000)
        # Inject base href so relative URLs (CSS, images) resolve to the live site.
        await page.evaluate("""(href) => {
            const base = document.createElement('base');
            base.href = href;
            document.head.insertBefore(base, document.head.firstChild);
        }""", url)
        html = await page.content()
        out.write_text(html, encoding="utf-8")
        print(f"saved {len(html):,} bytes → {out.name}")
    except Exception as e:
        print(f"FAILED: {e}")
    finally:
        await page.close()


async def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            for name, url in PAGES.items():
                await cache_one(name, url, browser)
        finally:
            await browser.close()
    print(f"\nDone. Snapshots in {OUT_DIR}")
    print("To use: set USE_CACHED_PAGES=true in backend/.env")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
