"""
scripts/screenshot_habitat_map.py
-----------------------------------
Renders the live /habitat?airport=MD1 Flask route in headless
Chromium and saves three static PNGs:
  docs/img/md1_habitat_official.png  (Method A only)
  docs/img/md1_habitat_model.png     (Method B only)
  docs/img/md1_habitat_compare.png   (swipe split-view)

Starts its own Flask subprocess (same app.py, a non-debug port) so this
can run standalone/in CI without a server already up.

Requires `playwright` (see requirements-dev.txt) and, once per machine:
    playwright install chromium

Usage:
    python scripts/screenshot_habitat_map.py
"""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = REPO_ROOT / "docs" / "img"
PORT = 5001  # app.py's __main__ block hardcodes this port
BASE_URL = f"http://127.0.0.1:{PORT}/habitat?airport=MD1"


def _wait_for_server(timeout=60):
    start = time.time()
    while time.time() - start < timeout:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


def main() -> None:
    # app.py hardcodes port=5001 in its __main__ block (not read from env),
    # so this just runs it unmodified rather than trying to parameterize it.
    proc = subprocess.Popen(
        [sys.executable, str(REPO_ROOT / "app.py")], cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        if not _wait_for_server():
            out = proc.stdout.read().decode(errors="replace") if proc.stdout else ""
            raise RuntimeError(f"Flask server did not come up within timeout.\n{out}")

        IMG_DIR.mkdir(parents=True, exist_ok=True)
        errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1600, "height": 1000})
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
            page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(7000)  # let the scan-reveal animation finish (5s) + layers load
            # Don't click #scan-skip here - the animation's own 5s timer has
            # already hidden it by this point; clicking a hidden element
            # would just time out. Skip is for a human who wants to jump
            # ahead sooner than this script needs to.

            # Official only
            page.uncheck("#chk-model")
            page.uncheck("#chk-topzones")
            page.wait_for_timeout(1000)
            page.screenshot(path=str(IMG_DIR / "md1_habitat_official.png"))

            # Model only
            page.uncheck("#chk-official")
            page.check("#chk-model")
            page.wait_for_timeout(1000)
            page.screenshot(path=str(IMG_DIR / "md1_habitat_model.png"))

            # Swipe compare
            page.check("#chk-official")
            page.check("#chk-model")
            page.check("#chk-swipe")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(IMG_DIR / "md1_habitat_compare.png"))

            browser.close()

        if errors:
            print("WARNING - browser console/page errors during screenshot:")
            for e in errors:
                print(f"  - {e}")
        print(f"Saved screenshots to {IMG_DIR}")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
