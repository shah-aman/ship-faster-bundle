"""
Screenshot Renderer — Takes screenshots of landing pages for TRIBE v2 testing

Usage:
    python screenshot.py <url> [output.png] [--full-page] [--width=1200] [--height=800]
    python screenshot.py --variants hero_a.html hero_b.html --output-dir ./screenshots

Requires: playwright (install with `pip install playwright && playwright install chromium`)
"""

import sys
import os
import argparse
import asyncio
from pathlib import Path
from typing import List, Optional


async def screenshot_url(url: str, output: str, full_page: bool = True, width: int = 1200, height: int = 800, selector: Optional[str] = None, wait_ms: int = 500):
    """Screenshot a single URL or local file."""
    from playwright.async_api import async_playwright

    # Auto-prepend file:// for local paths
    if not url.startswith(("http://", "https://", "file://", "data:")):
        url = f"file://{Path(url).resolve()}"

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=2)
        page = await context.new_page()

        # Load the page
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(wait_ms)

        # Screenshot the specific selector, the full page, or just the viewport
        if selector:
            element = await page.query_selector(selector)
            if not element:
                print(f"⚠ Selector '{selector}' not found, falling back to full page")
                await page.screenshot(path=output, full_page=True)
            else:
                await element.screenshot(path=output)
        elif full_page:
            await page.screenshot(path=output, full_page=True)
        else:
            await page.screenshot(path=output, full_page=False)

        await browser.close()
    print(f"✓ Screenshot saved: {output}")


async def screenshot_variants(urls: List[str], output_dir: str, full_page: bool = True, width: int = 1200, height: int = 800, selector: Optional[str] = None):
    """Screenshot multiple variants into the same output directory."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    for url in urls:
        name = Path(url).stem or "screenshot"
        output = f"{output_dir}/{name}.png"
        await screenshot_url(url, output, full_page, width, height, selector)


def main():
    parser = argparse.ArgumentParser(description="Screenshot landing pages for TRIBE v2 testing")
    parser.add_argument("url", nargs="?", help="URL or file:// path to screenshot")
    parser.add_argument("output", nargs="?", default="screenshot.png", help="Output PNG file")
    parser.add_argument("--full-page", action="store_true", default=True, help="Capture the full page (default: True)")
    parser.add_argument("--viewport", action="store_true", help="Capture only the viewport (overrides --full-page)")
    parser.add_argument("--width", type=int, default=1200, help="Viewport width")
    parser.add_argument("--height", type=int, default=800, help="Viewport height")
    parser.add_argument("--selector", type=str, help="CSS selector to capture (e.g. '.hero')")
    parser.add_argument("--variants", nargs="+", help="Multiple URLs/files to screenshot into output-dir")
    parser.add_argument("--output-dir", type=str, default="./screenshots", help="Output directory for variants")
    parser.add_argument("--wait", type=int, default=500, help="Wait time (ms) after page load")

    args = parser.parse_args()

    if args.variants:
        asyncio.run(screenshot_variants(
            args.variants,
            args.output_dir,
            full_page=not args.viewport,
            width=args.width,
            height=args.height,
            selector=args.selector,
        ))
    elif args.url:
        asyncio.run(screenshot_url(
            args.url,
            args.output,
            full_page=not args.viewport,
            width=args.width,
            height=args.height,
            selector=args.selector,
            wait_ms=args.wait,
        ))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
