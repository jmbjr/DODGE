#!/usr/bin/env python3
"""Run the Hub in Chromium and optionally collect a mobile-friendly screenshot report."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]


def capture(report, page, label, revision, version, *, full=False):
    if report is None:
        return
    image = ImageReader(BytesIO(page.screenshot(full_page=full, animations="disabled")))
    w, h = image.getSize()
    viewport = page.viewport_size
    report.setPageSize((w, h + 54))
    report.drawImage(image, 0, 0, w, h)
    report.setFont("Helvetica-Bold", 15)
    report.drawString(12, h + 33, label)
    report.setFont("Helvetica", 10)
    report.drawString(12, h + 13, f"{viewport['width']} x {viewport['height']}   /   Chromium {version}   /   {revision[:12]}")
    report.showPage()


def run(executable=None, source_sha="2c"*20, report_path=None):
    report = Canvas(str(report_path)) if report_path else None
    if report:
        report.setTitle(f"DODGE deck review - {source_sha}")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path in ("draft/v0.2.1/examples", "tools", "hub-src"):
            shutil.copytree(ROOT / path, root / path)
        for name in ("index.html", "hub.js", "hub.css", "hub-pips.css",
                     "start-with-a-deck.html", "deck-facilitator.html"):
            shutil.copyfile(ROOT / name, root / name)
        subprocess.run([sys.executable, str(root / "tools/build_example_hub.py"),
                        "--source-sha", source_sha], cwd=root, check=True)
        catalog = json.loads((root / "examples/catalog.json").read_text())
        paths = [root / entry["latest"] for entry in catalog["entries"][:2]]
        assert (paths[0].parent / "app.js").read_bytes() == (paths[1].parent / "app.js").read_bytes()
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root))
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        url = f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=executable)
                print(f"Chromium {browser.version}", flush=True)
                try:
                    snapshot = partial(capture, report, revision=source_sha, version=browser.version)
                    for width, height in ((390, 844), (1280, 800)):
                        context = browser.new_context(viewport={"width": width, "height": height})
                        a, b = context.new_page(), context.new_page()
                        for page, name, n in ((a, "Standard 52-card deck", 52), (b, "Eight-card study", 8)):
                            page.goto(url)
                            if page is a:
                                page.get_by_role("heading", name="Eight-card study", exact=True).wait_for()
                                page.locator("#catalog").evaluate("el => el.scrollIntoView()")
                                snapshot(page, "Choose a deck")
                            page.locator(".catalog-card").filter(has=page.get_by_role("heading", name=name, exact=True)).get_by_role("link", name="Open Web").click()
                            page.wait_for_function("(n) => document.getElementById('deckCount').textContent === '('+n+')'", arg=n)
                            assert page.locator("#inventory article").count() == n
                            page.locator("#draw").click()
                            assert page.locator("#deckCount").inner_text() == f"({n-1})"
                            assert page.locator("#drawn article").get_attribute("title") == "Ace of Clubs"
                            assert page.locator("#drawn").get_attribute("data-owner") == "demo-session"
                            assert page.locator("#drawn").get_attribute("data-destination") == "player-hand"
                            snapshot(page, f"{name} after Draw")
                        b.locator("#reset").click()
                        assert b.locator("#deckCount").inner_text() == "(8)"
                        assert a.locator("#deckCount").inner_text() == "(51)"
                        a.locator("#discardButton").click()
                        a.locator("#draw").click()
                        assert a.locator("#drawn article").get_attribute("title") == "2 of Clubs"
                        snapshot(a, "Standard deck after discard and second draw")
                        a.locator("#reset").click()
                        assert a.locator("#deckCount").inner_text() == "(52)"
                        # Browser-only disposable inputs: change the served JSON,
                        # never the source, generated files, metadata or app bytes.
                        def open_variant(name, mode):
                            page = context.new_page()
                            page.add_init_script("Math.random = () => 0")
                            def change(route):
                                response = route.fetch()
                                payload = response.json()
                                if mode == "omit-shuffle":
                                    payload["behaviors"] = [b for b in payload["behaviors"] if b["type"] != "shuffle"]
                                elif mode == "replacement":
                                    next(b for b in payload["behaviors"] if b["type"] == "draw")["replacement"] = True
                                elif mode == "numeric-hash":
                                    payload["identity"]["sha256"] = 42
                                elif mode == "missing-name":
                                    del payload["cards"][0]["name"]
                                else:
                                    raise AssertionError(mode)
                                route.fulfill(response=response, json=payload)
                            page.route("**/web.json", change)
                            page.goto(url)
                            page.locator(".catalog-card").filter(has=page.get_by_role("heading", name=name, exact=True)).get_by_role("link", name="Open Web").click()
                            return page

                        for name, n, third in (("Standard 52-card deck", 52, "3 of Clubs"),
                                                ("Eight-card study", 8, "Queen of Clubs")):
                            changed = open_variant(name, "omit-shuffle")
                            changed.wait_for_function("n => document.getElementById('deckCount').textContent === '('+n+')'", arg=n)
                            assert changed.locator("#shuffle").is_disabled()
                            assert changed.locator("#shuffleLesson").is_hidden()
                            assert "Shuffle is not declared" in changed.locator("#support").inner_text()
                            for i in range(3):
                                changed.locator("#draw").click()
                                if i < 2:
                                    changed.locator("#discardButton").click()
                            assert changed.locator("#drawn article").get_attribute("title") == third
                            changed.locator("#reset").click()
                            assert changed.locator("#deckCount").inner_text() == f"({n})"
                            assert changed.locator("#shuffle").is_disabled()
                            changed.close()
                            for mode, diagnostic in (("replacement", "replacement is unsupported"),
                                                     ("numeric-hash", "identity.sha256"),
                                                     ("missing-name", "cards[0].name")):
                                rejected = open_variant(name, mode)
                                rejected.wait_for_function("s => document.getElementById('hint').textContent.includes(s)", arg=diagnostic)
                                assert "Cannot play this deck:" in rejected.locator("#hint").inner_text()
                                assert rejected.locator("#lesson").is_hidden()
                                assert rejected.locator("#inventory article").count() == 0
                                assert rejected.locator("#drawn article").count() == 0
                                assert rejected.locator("#drawn").get_attribute("data-owner") is None
                                assert rejected.locator("#deckCount").inner_text() == ""
                                assert rejected.locator("#discardCount").inner_text() == ""
                                assert rejected.locator("#identity").inner_text() == ""
                                for control in ("draw", "discardButton", "shuffle", "reset"):
                                    button = rejected.locator("#" + control)
                                    assert button.is_disabled()
                                    assert button.evaluate("el => el.onclick === null")
                                rejected.close()
                        guide = context.new_page()
                        guide.goto(url)
                        guide.get_by_role("link", name="Start with a deck").click()
                        assert guide.get_by_role("heading", name="Start with a deck").is_visible()
                        snapshot(guide, "Start with a deck", full=True)
                        guide.get_by_role("link", name="Facilitator guide").click()
                        assert guide.get_by_role("heading", name="Deck facilitator guide").is_visible()
                        snapshot(guide, "Facilitator guide", full=True)
                        print(f"PASS Chromium {width}x{height}: Hub, two draws, isolated reset, declaration changes, malformed input, guides")
                        context.close()
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            worker.join()
    if report:
        report.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium-executable", help="Optional installed Chromium binary")
    parser.add_argument("--source-sha", default="2c"*20, help="Source commit for the disposable build")
    parser.add_argument("--report", type=Path, help="Write a PDF of screenshots on success")
    args = parser.parse_args()
    run(args.chromium_executable, args.source_sha, args.report)
