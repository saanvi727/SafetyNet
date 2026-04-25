"""Shared Playwright bootstrap. Headed Chromium so judges can watch the agent work."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from agent.computer_use_loop import VIEWPORT_H, VIEWPORT_W

CACHED_PAGES_DIR = Path(__file__).parent / "cached_pages"


def use_cached_pages() -> bool:
    return os.environ.get("USE_CACHED_PAGES", "false").lower() == "true"


def cached_url(name: str) -> str | None:
    """Return file:// URL of a cached snapshot if it exists, else None."""
    p = CACHED_PAGES_DIR / name
    return f"file://{p.resolve()}" if p.exists() else None


def resolve_url(live_url: str, cached_filename: str) -> str:
    """Choose live or cached URL based on env. Falls through to live if cache missing."""
    if use_cached_pages():
        cu = cached_url(cached_filename)
        if cu:
            return cu
    return live_url


@asynccontextmanager
async def browser_page(*, headless: bool | None = None):
    """Yield (browser, context, page). Headed by default so the demo is visible."""
    if headless is None:
        headless = os.environ.get("HEADLESS", "false").lower() == "true"
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=headless)
        context: BrowserContext = await browser.new_context(
            viewport={"width": VIEWPORT_W, "height": VIEWPORT_H},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/121.0 Safari/537.36"
            ),
        )
        page: Page = await context.new_page()
        try:
            yield browser, context, page
        finally:
            await context.close()
            await browser.close()
