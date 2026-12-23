"""Open every page at every size in the pre-push visual check, and fail if one looks broken.

  pip install -r .github/scripts/requirements.txt
  playwright install chromium
  python .github/scripts/check_browser.py

Set BROWSER_CHANNEL=msedge to use the installed Edge instead of downloading Chromium.
Screenshots go to .tmp_screenshots/. They still need a human look: this finds overflow,
errors and pop-ups that don't fit, not ugly layouts.
The same file is used in HamilinStar, HamilinGuide, HamilinHub and HamishLacmane.
"""

import functools
import os
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".tmp_screenshots"
# The table in AGENTS.md, "Pre-push visual check".
SIZES = [(360, 740), (375, 812), (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1920, 1080)]

OVERFLOW = """() => {
  const vw = document.documentElement.clientWidth;
  const found = [...document.querySelectorAll('body *')].filter(e => {
    const r = e.getBoundingClientRect();
    return r.width && (r.right > vw + 1 || r.left < -1) &&
      !e.closest('.table-wrap, .msel-panel, [hidden], .guide-modal-backdrop:not(.open)');
  }).slice(0, 5).map(e => `${e.tagName.toLowerCase()}.${e.className} sticks out`);
  if (document.documentElement.scrollWidth > vw + 1) found.unshift('page scrolls sideways');
  return found;
}"""

MODAL = """() => {
  const box = document.querySelector('.guide-modal').getBoundingClientRect();
  const close = document.querySelector('.guide-modal-close').getBoundingClientRect();
  const fits = r => r.width && r.top >= 0 && r.left >= 0 && r.bottom <= innerHeight && r.right <= innerWidth;
  return [!fits(box) && 'pop-up does not fit the screen', !fits(close) && 'pop-up close button is off screen'].filter(Boolean);
}"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def check(page, site, path, width):
    found = []
    # Browsers ask for /favicon.ico by themselves, so a site without one is not a fault.
    ours = lambda url: url.startswith(site) and not url.endswith("/favicon.ico")
    on_console = lambda m: m.type == "error" and ours(m.location["url"]) and found.append(f"console error: {m.text}")
    on_error = lambda e: found.append(f"script error: {e}")
    on_response = lambda r: r.status >= 400 and ours(r.url) and found.append(f"{r.status} for {r.url[len(site):]}")
    listeners = {"console": on_console, "pageerror": on_error, "response": on_response}
    for name, listener in listeners.items():
        page.on(name, listener)
    page.goto(f"{site}/{path}", wait_until="networkidle")
    found += page.evaluate(OVERFLOW)
    shot = f"{path.removesuffix('.html').replace('/', '-')}-{width}"
    page.screenshot(path=SHOTS / f"{shot}.png")
    card = page.locator(".rcard:visible").first
    if card.count():
        card.click()
        page.locator(".guide-modal-backdrop.open").wait_for(timeout=5000)
        found += page.evaluate(MODAL)
        page.screenshot(path=SHOTS / f"{shot}-popup.png")
    for name, listener in listeners.items():
        page.remove_listener(name, listener)
    return found


def main():
    SHOTS.mkdir(exist_ok=True)
    paths = subprocess.run(["git", "ls-files", "*.html"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    paths = sorted(p for p in paths if p)
    site, failures = serve(), 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.environ.get("BROWSER_CHANNEL"))
        page = browser.new_page()
        for path in paths:
            for width, height in SIZES:
                page.set_viewport_size({"width": width, "height": height})
                found = check(page, site, path, width)
                failures += bool(found)
                print(f"{'FAIL' if found else 'pass'}  {path:22} {width}x{height}")
                for item in found:
                    print(f"{'::error::' if os.environ.get('GITHUB_ACTIONS') else '      '}{path} at {width}x{height}: {item}")
        browser.close()
    print(f"{len(paths)} page(s) x {len(SIZES)} sizes: {failures} failed.")
    return 1 if failures or not paths else 0


if __name__ == "__main__":
    sys.exit(main())
