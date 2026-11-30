"""
scripts/screenshot_massey_map.py
---------------------------------
Renders docs/index.html (the Massey Aerodrome map) in headless Chromium
and saves a static PNG to docs/img/massey-layers.png, with the context
layers (wetlands, water, protected land) switched on and the view zoomed
out enough to show the 13 km ring.

Requires `playwright` (see requirements-dev.txt) and, once per machine:
    playwright install chromium

Usage:
    python scripts/screenshot_massey_map.py
"""

from __future__ import annotations

import http.server
import socketserver
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
OUT_PATH = DOCS_DIR / "img" / "massey-layers.png"
PORT = 8731
LAYER_LABELS_TO_ENABLE = ["Wetlands", "Water (streams", "Other protected land"]


def _serve_docs_dir():
    handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(
        *args, directory=str(DOCS_DIR), **kwargs
    )
    httpd = socketserver.TCPServer(("", PORT), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def main() -> None:
    httpd = _serve_docs_dir()
    errors: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 1000})
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            page.goto(f"http://localhost:{PORT}/index.html", wait_until="networkidle")
            time.sleep(2)

            for _ in range(2):
                page.click(".leaflet-control-zoom-out")
                time.sleep(0.5)

            for label_text in LAYER_LABELS_TO_ENABLE:
                checkbox = page.locator(f"label:has-text('{label_text}') input[type=checkbox]")
                if checkbox.count() > 0 and not checkbox.first.is_checked():
                    checkbox.first.check()

            time.sleep(4)  # let Esri imagery tiles finish loading at the new zoom level
            OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(OUT_PATH))
            browser.close()
    finally:
        httpd.shutdown()

    if errors:
        print("WARNING - browser console/page errors during screenshot:")
        for e in errors:
            print(f"  - {e}")
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
