#!/usr/bin/env python3
"""Example-local derivative of the pinned Standard 52; not a Web contract."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / "standard-52-card-deck"
DOCUMENT = "standard-52-card-deck.dodge.json"
CATALOG = "data/standard-52-card-catalog.json"
PIN = {
    "study_id": "eight-card-study",
    "base_revision": "eb10c28d692ea90303be530e59ba63c959c6538a",
    "base_document": "standard-52-card-deck.reference-example",
    "base_collection": "standard-deck",
    "base_document_sha256": "443c97d241ed23c8fbbaf7c9270ac724629b3cfa16d74d2e9d3539fc944ef226",
    "catalog": {"id": "standard-52-card-deck", "version": "1.0.0",
                "sha256": "eca0b58f3346627b5bab268841316162c053c3c44d71d33cbcf12537cfc1ee6b"},
}
EXPECTED = tuple(f"cards:{rank}-of-{suit}" for suit in ("clubs", "hearts")
                 for rank in ("ace", "2", "queen", "king"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parent_model(parent=PARENT):
    """Fail closed on source drift before running the existing strict resolver."""
    if digest(parent / DOCUMENT) != PIN["base_document_sha256"]:
        raise ValueError("Pinned parent document mismatch")
    if digest(parent / CATALOG) != PIN["catalog"]["sha256"]:
        raise ValueError("Pinned catalog hash mismatch")
    raw = (parent / "resolve.py").read_bytes()
    blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    if blob != "6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be":
        raise ValueError("Pinned Standard 52 resolver mismatch")
    spec = importlib.util.spec_from_file_location("standard52_resolver", parent / "resolve.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model = module.resolve(parent / DOCUMENT)
    if (model["document_id"] != PIN["base_document"] or
            model["deck_ref"] != PIN["base_collection"] or model["catalog"] != PIN["catalog"]):
        raise ValueError("Parent identity mismatch")
    return model


def resolve(selection_path=ROOT / "selection.json", parent=PARENT):
    base = parent_model(parent)
    data = json.loads(selection_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or {k: v for k, v in data.items() if k != "selection"} != PIN:
        raise ValueError("Study identity or source pin mismatch")
    refs = data.get("selection")
    if not isinstance(refs, list) or len(refs) != 8 or not all(isinstance(r, str) for r in refs):
        raise ValueError("Expected exactly eight string references")
    by_ref = {"cards:" + c["id"]: c for c in base["cards"]}
    if any(r not in by_ref for r in refs):
        raise ValueError("Unknown source reference")
    if len(set(refs)) != 8:
        raise ValueError("Duplicate source reference")
    if tuple(refs) != EXPECTED:
        raise ValueError("Wrong teaching selection or order")
    return {
        "study_id": data["study_id"],
        "lineage": data,
        "dodge_version": base["dodge_version"],
        "component": base["component"], "card_back": base["card_back"],
        "behaviors": base["behaviors"],
        "cards": [{**by_ref[r], "position": i, "source_ref": r,
                   "source_position": by_ref[r]["position"]} for i, r in enumerate(refs)],
    }


class StudyPile:
    """Fixture-only state: no player binding or production shuffle algorithm."""
    def __init__(self, model):
        self.initial = tuple(c["id"] for c in model["cards"])
        self.reset()

    def reset(self):
        self.remaining = list(self.initial)
        self.drawn = []

    def draw(self):
        if not self.remaining:
            raise ValueError("Pile exhausted")
        card = self.remaining.pop(0)
        self.drawn.append(card)
        return card

    def reorder(self, order):
        if sorted(order) != sorted(self.remaining):
            raise ValueError("Not a permutation of remaining cards")
        self.remaining = list(order)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(resolve(), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
