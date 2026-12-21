#!/usr/bin/env python3
"""Optional real Chromium smoke test; no CI dependency."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path in ("draft/v0.2.1/examples", "tools", "hub-src"):
            shutil.copytree(ROOT / path, root / path)
        for name in ("index.html", "hub.js", "hub.css", "hub-pips.css",
                     "start-with-a-deck.html", "deck-facilitator.html"):
            shutil.copyfile(ROOT / name, root / name)
        subprocess.run([sys.executable, str(root / "tools/build_example_hub.py"),
                        "--source-sha", "2c"*20], cwd=root, check=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root))
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        url = f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    for width, height in ((1280, 800), (390, 844)):
                        context = browser.new_context(viewport={"width": width, "height": height})
                        a, b = context.new_page(), context.new_page()
                        for page, name, n in ((a, "Standard 52-card deck", 52), (b, "Eight-card study", 8)):
                            page.goto(url)
                            page.locator(".catalog-card").filter(has=page.get_by_role("heading", name=name, exact=True)).get_by_role("link", name="Open Web").click()
                            page.wait_for_function("(n) => document.getElementById('deckCount').textContent === '('+n+')'", arg=n)
                            assert page.locator("#inventory article").count() == n
                            page.locator("#draw").click()
                            assert page.locator("#deckCount").inner_text() == f"({n-1})"
                            assert page.locator("#drawn article").get_attribute("title") == "Ace of Clubs"
                            assert page.locator("#drawn").get_attribute("data-owner") == "demo-session"
                            assert page.locator("#drawn").get_attribute("data-destination") == "player-hand"
                        b.locator("#reset").click()
                        assert b.locator("#deckCount").inner_text() == "(8)"
                        assert a.locator("#deckCount").inner_text() == "(51)"
                        a.locator("#discardButton").click()
                        a.locator("#draw").click()
                        assert a.locator("#drawn article").get_attribute("title") == "2 of Clubs"
                        a.locator("#reset").click()
                        assert a.locator("#deckCount").inner_text() == "(52)"
                        guide = context.new_page()
                        guide.goto(url)
                        guide.get_by_role("link", name="Start with a deck").click()
                        assert guide.get_by_role("heading", name="Start with a deck").is_visible()
                        guide.get_by_role("link", name="Facilitator guide").click()
                        assert guide.get_by_role("heading", name="Deck facilitator guide").is_visible()
                        print(f"PASS Chromium {width}x{height}: Hub, two draws, isolated reset, guides")
                        context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join()


if __name__ == "__main__":
    run()
