import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from study import CATALOG, DOCUMENT, EXPECTED, PARENT, ROOT, StudyPile, parent_model, resolve


class StudyTests(unittest.TestCase):
    def test_rebuild_and_lineage(self):
        first, second = resolve(), resolve()
        self.assertEqual(first, second)
        parent = parent_model()
        self.assertEqual(len(parent["cards"]), 52)
        self.assertEqual([c["source_ref"] for c in first["cards"]], list(EXPECTED))
        self.assertEqual([c["position"] for c in first["cards"]], list(range(8)))
        for card in first["cards"]:
            original = parent["cards"][card["source_position"]]
            self.assertEqual({k: v for k, v in card.items() if k not in ("position", "source_ref", "source_position")},
                             {k: v for k, v in original.items() if k != "position"})
        for key in ("component", "card_back", "behaviors"):
            self.assertEqual(first[key], parent[key])
        self.assertEqual(first["behaviors"], [{"type": "shuffle"}, {"type": "draw", "replacement": False, "destination": "player-hand"}])
        self.assertEqual(first["lineage"]["catalog"], parent["catalog"])

    def test_invalid_selection_and_pins(self):
        original = json.loads((ROOT / "selection.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "selection.json"
            for label, change, message in [
                ("unknown", lambda d: d["selection"].__setitem__(0, "cards:joker"), "Unknown"),
                ("duplicate", lambda d: d["selection"].__setitem__(0, d["selection"][1]), "Duplicate"),
                ("count", lambda d: d["selection"].pop(), "exactly eight"),
                ("selection", lambda d: d["selection"].__setitem__(0, "cards:3-of-clubs"), "Wrong teaching"),
                ("order", lambda d: d["selection"].reverse(), "Wrong teaching"),
                ("revision", lambda d: d.update(base_revision="bad"), "pin mismatch"),
                ("collection", lambda d: d.update(base_collection="bad"), "pin mismatch"),
                ("version", lambda d: d["catalog"].update(version="bad"), "pin mismatch"),
                ("hash", lambda d: d["catalog"].update(sha256="bad"), "pin mismatch"),
            ]:
                with self.subTest(label=label):
                    variant = copy.deepcopy(original)
                    change(variant)
                    path.write_text(json.dumps(variant))
                    with self.assertRaisesRegex(ValueError, message):
                        resolve(path)

    def test_changed_source_bytes(self):
        for file, message in [(DOCUMENT, "parent document mismatch"), (CATALOG, "catalog hash mismatch"), ("resolve.py", "resolver mismatch")]:
            with self.subTest(file=file), tempfile.TemporaryDirectory() as tmp:
                parent = Path(tmp) / "parent"
                shutil.copytree(PARENT, parent)
                with (parent / file).open("ab") as stream:
                    stream.write(b"\n")
                with self.assertRaisesRegex(ValueError, message):
                    resolve(parent=parent)

    def test_original_rejects_eight(self):
        spec = importlib.util.spec_from_file_location("original", PARENT / "resolve.py")
        original = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(original)
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            shutil.copytree(PARENT, parent)
            path = parent / DOCUMENT
            doc = json.loads(path.read_text())
            members = doc["objects"]["standard-deck"]["members"]
            doc["objects"]["standard-deck"]["members"] = [m for m in members if m["entity_ref"] in EXPECTED]
            path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(original.ResolutionError, "52 canonical cards exactly once"):
                original.resolve(path)

    def test_independent_piles(self):
        parent_before = parent_model()
        source_before = [(PARENT / p).read_bytes() for p in (DOCUMENT, CATALOG, "resolve.py")]
        model = resolve()
        before = copy.deepcopy(model)
        a, b = StudyPile(model), StudyPile(model)
        self.assertEqual(a.draw(), "ace-of-clubs")
        self.assertEqual((len(a.remaining), len(b.remaining)), (7, 8))
        a.reorder(list(reversed(a.remaining)))
        self.assertEqual(a.remaining, list(reversed(a.initial[1:])))
        self.assertEqual(b.remaining, list(b.initial))
        self.assertEqual(b.drawn, [])
        state = copy.deepcopy(vars(a))
        with self.assertRaises(ValueError):
            a.reorder([])
        self.assertEqual(vars(a), state)
        while a.remaining:
            a.draw()
        self.assertEqual(sorted(a.drawn), sorted(a.initial))
        state = copy.deepcopy(vars(a))
        with self.assertRaisesRegex(ValueError, "exhausted"):
            a.draw()
        self.assertEqual(vars(a), state)
        a.reset()
        self.assertEqual(a.remaining, list(a.initial))
        self.assertEqual(a.drawn, [])
        self.assertEqual(b.remaining, list(b.initial))
        self.assertEqual(b.drawn, [])
        self.assertEqual(model, before)
        self.assertEqual(parent_model(), parent_before)
        self.assertEqual([(PARENT / p).read_bytes() for p in (DOCUMENT, CATALOG, "resolve.py")], source_before)


if __name__ == "__main__":
    unittest.main()
