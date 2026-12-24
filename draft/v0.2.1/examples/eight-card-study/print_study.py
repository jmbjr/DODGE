#!/usr/bin/env python3
"""Generate an example-local, non-release eight-card Web/print proof."""
import argparse
import hashlib
import importlib.util
import re
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location("hub", ROOT / "tools/build_example_hub.py")
hub = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hub)

# The existing face/back renderer is fixed at these dimensions. Fail rather
# than reinterpret a different neutral size. This is not a generic exporter.
WIDTH, HEIGHT = 180, 252
POSITIONS = tuple((39.6 + col * WIDTH, y)
                  for y in (298.8, 39.6) for col in range(3))
TITLE = "DODGE Eight-card study - print proof"


def back_position(x, y):
    """Provisional portrait long-edge duplex: reflect the slot, not the art."""
    return letter[0] - x - WIDTH, y


def validate_pair(neutral, web):
    cards = neutral["cards"]
    refs = [c["source_ref"] for c in cards]
    if (len(cards) != 8 or len(set(refs)) != 8 or
            refs != neutral["lineage"]["selection"] or
            [c["position"] for c in cards] != list(range(8)) or
            any(c["source_ref"] != "cards:" + c["id"] for c in cards)):
        raise ValueError("Study membership/order mismatch")
    component = neutral["component"]
    if (component["dimensions"] != {"unit": "in", "width": 2.5, "height": 3.5} or
            component["form"] != "card" or component["two_sided"] is not True or
            component["shared_back_ref"] != "cards:standard-back"):
        raise ValueError("Existing renderer requires exact 2.5 x 3.5 inch two-sided cards")
    if (web["cards"] != cards or web["component"] != component or
            web["card_back"] != neutral["card_back"] or
            web["provenance"]["lineage"] != neutral["lineage"]):
        raise ValueError("Web/print identity, size or provenance mismatch")


def render_pdf(path, cards, source_sha):
    """Use inherited face/back art; only study imposition and labels differ."""
    pdf = Canvas(str(path), pagesize=letter, pageCompression=1, invariant=1)
    pdf.setTitle(TITLE)
    pdf.setAuthor("DODGE Example Hub")
    total = (len(cards) + 5) // 6
    for start in range(0, len(cards), 6):
        chunk = cards[start:start + 6]
        for side in ("front", "back"):
            pdf.setFont("Helvetica-Bold", 18)
            pdf.drawString(39.6, 742, TITLE)
            pdf.setFont("Helvetica-Bold", 13)
            pdf.drawString(39.6, 716, f"{side.title()} sheet {start // 6 + 1}/{total}")
            pdf.setFont("Helvetica", 10)
            pdf.drawString(39.6, 694, "US Letter | 100% / Actual size | portrait, flip on long edge")
            pdf.drawString(39.6, 678, "Digital proof only - physical print and registration not accepted")
            pdf.setFont("Helvetica", 8)
            pdf.drawString(39.6, 662, f"DODGE source {source_sha}")
            for card, (x, y) in zip(chunk, POSITIONS):
                if side == "front":
                    hub.draw_card(pdf, card, x, y)
                else:
                    hub.draw_back(pdf, *back_position(x, y))
            pdf.showPage()
    pdf.save()


def build(out, source_sha):
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("Supply an exact 40-character source revision")
    out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError("Proof output must be outside the repository")
    candidate, diagnostic = hub.study_candidate(source_sha)
    if diagnostic:
        raise ValueError(diagnostic)
    neutral, web, policy = candidate  # one resolution, two projections
    validate_pair(neutral, web)
    out.mkdir(parents=True, exist_ok=False)
    hub.write_json(out / "resolved.json", neutral)
    hub.write_json(out / "web.json", web)
    render_pdf(out / "study-print.pdf", neutral["cards"], source_sha)
    files = ("resolved.json", "web.json", "study-print.pdf")
    manifest = {
        "status": "digital-proof-not-release", "source_sha": source_sha,
        "identity": web["identity"], "provenance": web["provenance"],
        "component": neutral["component"], "card_back": neutral["card_back"],
        "web_policy": policy, "page_size_pt": list(letter),
        "scale": 1, "flip": "portrait-long-edge (provisional)",
        "sheets": 2, "pages": 4,
        "cards": [{"id": c["id"], "source_ref": c["source_ref"],
                   "source_position": c["source_position"], "position": i,
                   "sheet": i // 6 + 1, "front_xy_pt": list(POSITIONS[i % 6]),
                   "back_xy_pt": list(back_position(*POSITIONS[i % 6]))}
                  for i, c in enumerate(neutral["cards"])],
        "sha256": {name: hashlib.sha256((out / name).read_bytes()).hexdigest()
                   for name in files},
    }
    hub.write_json(out / "proof.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--out", required=True, type=Path, help="New directory outside repository")
    args = parser.parse_args()
    build(args.out, args.source_sha)
    print(f"Wrote digital proof to {args.out}")


if __name__ == "__main__":
    main()
