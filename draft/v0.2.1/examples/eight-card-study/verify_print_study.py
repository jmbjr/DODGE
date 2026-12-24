"""Inspect actual PDF paths and raster faces; requires PyMuPDF in addition to ReportLab."""
import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from reportlab.pdfgen.canvas import Canvas

import print_study as proof

SOURCE = "07924bf61c7f1f642ba2996d27c5f80b7ff8c03a"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rects(page):
    # These inherited card outlines are one vector path per physical card.
    return sorted((tuple(round(v, 2) for v in d["rect"]) for d in page.get_drawings()),
                  key=lambda r: (r[1], r[0]))


def verify_pdf(path, cards):
    """Independently check page geometry and actual raster against the resolved order."""
    # Top-left PDF-inspection coordinates, derived from the parent layout.
    # Independent of the candidate's imposition and manifest.
    fronts = [(x, y, x + 180, y + 252)
              for y in (241.2, 500.4) for x in (39.6, 219.6, 399.6)]
    area = fitz.Rect(0, 230, 612, 792)
    with fitz.open(path) as doc:
        require(len(doc) == 4 and doc.metadata["title"] == proof.TITLE, "PDF title/page count")
        for sheet in range(2):
            chunk = cards[6 * sheet:6 * sheet + 6]
            expected = fronts[:len(chunk)]
            actual_front, actual_back = (rects(doc[2 * sheet + i]) for i in (0, 1))
            require(actual_front == expected, "Front card count, position or dimensions")
            reflected = sorted([(round(612 - x1, 2), y0, round(612 - x0, 2), y1)
                                for x0, y0, x1, y1 in actual_back], key=lambda r: (r[1], r[0]))
            require(reflected == actual_front, "Back alignment/count/dimensions under long-edge flip")
            for side in range(2):
                page = doc[2 * sheet + side]
                require(tuple(page.rect) == (0, 0, 612, 792), "US Letter page dimensions")
                require(f"{'Back' if side else 'Front'} sheet {sheet + 1}/2" in page.get_text(), "Sheet label")
                for x0, y0, x1, y1 in rects(page):
                    require(round(x1 - x0, 2) == 180 and round(y1 - y0, 2) == 252 and
                            round(min(x0, y0, 612 - x1, 792 - y1), 2) >= 32.4,
                            "Trim size or digital page margin")
                if not side:
                    for card, box in zip(chunk, expected):
                        spans = [span for block in page.get_text("dict", clip=fitz.Rect(box))["blocks"]
                                 for line in block.get("lines", []) for span in line["spans"]]
                        texts = [span["text"] for span in spans]
                        rank, suit = card["rank_label"], card["suit_symbol"]
                        order = card["rank_order"]
                        require(texts.count(rank) == (3 if order > 10 else 2) and
                                texts.count(suit) == (4 if order == 2 else 3) and
                                all(t in (rank, suit) for t in texts), "Rendered rank/suit or pip count")
                        require(all(span["color"] == (0xff0000 if card["color"] == "red" else 0)
                                    and fitz.Rect(box).contains(fitz.Rect(span["bbox"]))
                                    for span in spans), "Rendered face color or clipping")
                # The expected reference uses the same accepted art functions,
                # but draws independently from ordered resolved cards at the
                # expected locations. Compare actual rendered pixels, including
                # all empty slots, not metadata/labels or a browser screenshot.
                buf = io.BytesIO()
                c = Canvas(buf, pagesize=(612, 792))
                for card, (x0, y0, x1, y1) in zip(chunk, expected):
                    if side:
                        proof.hub.draw_back(c, 612 - x1, 792 - y1)
                    else:
                        proof.hub.draw_card(c, card, x0, 792 - y1)
                c.showPage()
                c.save()
                with fitz.open(stream=buf.getvalue(), filetype="pdf") as ref:
                    a = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=area, alpha=False)
                    b = ref[0].get_pixmap(matrix=fitz.Matrix(2, 2), clip=area, alpha=False)
                    require(a.samples == b.samples, "Rendered face/back order, art or blank slots")


class PrintStudyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        candidate, diagnostic = proof.hub.study_candidate(SOURCE)
        self.assertIsNone(diagnostic)
        self.neutral, self.web, _ = candidate
        self.cards = self.neutral["cards"]

    def test_proof_and_web(self):
        out = self.root / "proof"
        manifest = proof.build(out, SOURCE)
        for name, digest in manifest["sha256"].items():
            self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)
        neutral = json.loads((out / "resolved.json").read_text())
        web = json.loads((out / "web.json").read_text())
        proof.validate_pair(neutral, web)
        self.assertEqual(neutral, self.neutral)
        self.assertEqual(web, self.web)
        verify_pdf(out / "study-print.pdf", self.cards)

    def test_invalid_input(self):
        for kind in ("missing", "duplicate", "reordered", "size"):
            with self.subTest(kind=kind):
                model = copy.deepcopy(self.neutral)
                cards = model["cards"]
                if kind == "missing":
                    cards.pop()
                elif kind == "duplicate":
                    cards[-1] = cards[0]
                elif kind == "reordered":
                    cards[0], cards[1] = cards[1], cards[0]
                else:
                    model["component"]["dimensions"]["width"] = 2
                with self.assertRaises(ValueError):
                    proof.validate_pair(model, self.web)

    def test_rendered_missing_duplicate_reordered(self):
        variants = ((self.cards[:-1], "Front card count"),
                    (self.cards[:-1] + [self.cards[0]], "Rendered rank/suit"),
                    (self.cards[1:2] + self.cards[:1] + self.cards[2:], "Rendered rank/suit"))
        for cards, diagnostic in variants:
            with self.subTest(cards=[c["id"] for c in cards]):
                path = self.root / "bad.pdf"
                proof.render_pdf(path, cards, SOURCE)
                with self.assertRaisesRegex(ValueError, diagnostic):
                    verify_pdf(path, self.cards)

    def test_rendered_wrong_size(self):
        draw = proof.hub.draw_card

        def undersized(canvas, card, x, y):
            canvas.saveState()
            canvas.translate(x, y)
            canvas.scale(.9, 1)
            draw(canvas, card, 0, 0)
            canvas.restoreState()

        path = self.root / "size.pdf"
        with patch.object(proof.hub, "draw_card", undersized):
            proof.render_pdf(path, self.cards, SOURCE)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            verify_pdf(path, self.cards)

    def test_same_slot_backs_fail(self):
        path = self.root / "unflipped.pdf"
        with patch.object(proof, "back_position", lambda x, y: (x, y)):
            proof.render_pdf(path, self.cards, SOURCE)
        with self.assertRaisesRegex(ValueError, "Back alignment"):
            verify_pdf(path, self.cards)

    def test_parent_unchanged(self):
        parent = proof.hub.load_resolver().resolve()
        self.assertEqual(len(parent["cards"]), 52)
        path = self.root / "parent.pdf"
        proof.hub.build_pdf(path, parent, SOURCE)
        with fitz.open(path) as doc:
            self.assertEqual(len(doc), 18)
            self.assertEqual(len(rects(doc[16])), 4)
            self.assertEqual(len(rects(doc[17])), 4)


if __name__ == "__main__":
    unittest.main()
