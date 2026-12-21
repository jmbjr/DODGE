#!/usr/bin/env python3
"""Build independent disposable fixtures and run the actual Standard 52 Web handlers."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = Path("draft/v0.2.1/examples/standard-52-card-deck")
SCHEMAS = Path("draft/v0.2.1/schemas")
BUILDER = Path("tools/build_example_hub.py")
APP = Path("hub-src/standard-52-app.js")
HARNESS = ROOT / "hub-src/test_standard_52_app.mjs"
DOCUMENT = "standard-52-card-deck.dodge.json"
MODES = {
    "baseline": None,
    "no-shuffle": None,
    "replacement": "replacement is unsupported",
    "destination": "Unsupported draw destination",
    "missing-draw": "requires a declared draw",
    "duplicate-draw": "Duplicate deck behavior",
    "unknown-operation": "Unsupported deck behavior",
    "draw-options": "Unsupported options",
    "missing-replacement": "replacement is unsupported",
    "missing-behaviors": "No deck behaviors declared; the Web example requires a declared draw.",
}


def change_document(path, mode):
    if mode == "baseline":
        return
    document = json.loads(path.read_text(encoding="utf-8"))
    deck = document["objects"]["standard-deck"]
    behaviors = deck["behaviors"]
    draw = next(b for b in behaviors if b["type"] == "draw")
    if mode == "no-shuffle":
        deck["behaviors"] = [b for b in behaviors if b["type"] != "shuffle"]
    elif mode == "replacement":
        draw["replacement"] = True
    elif mode == "destination":
        draw["destination"] = "other-player-hand"
    elif mode == "missing-draw":
        behaviors.remove(draw)
    elif mode == "duplicate-draw":
        behaviors.append(dict(draw))
    elif mode == "unknown-operation":
        behaviors.append({"type": "return"})
    elif mode == "draw-options":
        draw["parameters"] = {"example-unsupported": 1}
    elif mode == "missing-replacement":
        del draw["replacement"]
    elif mode == "missing-behaviors":
        del deck["behaviors"]
    else:
        raise AssertionError(mode)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def run(skip_schema=False, runtime_override=None):
    source_bytes = (ROOT / EXAMPLE / DOCUMENT).read_bytes()
    catalog_path = EXAMPLE / "data/standard-52-card-catalog.json"
    catalog_bytes = (ROOT / catalog_path).read_bytes()
    with tempfile.TemporaryDirectory(prefix="standard52-behavior-") as temporary:
        fixtures = Path(temporary)
        baseline_app = None
        baseline_cards = None
        baseline_resolved = None
        for index, (mode, diagnostic) in enumerate(MODES.items()):
            workspace = fixtures / mode
            workspace.mkdir()
            shutil.copytree(ROOT / EXAMPLE, workspace / EXAMPLE)
            if not skip_schema:
                shutil.copytree(ROOT / SCHEMAS, workspace / SCHEMAS)
            for relative in (BUILDER, APP):
                target = workspace / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            document = workspace / EXAMPLE / DOCUMENT
            change_document(document, mode)
            if not skip_schema:
                if mode == "missing-behaviors":
                    # Schema validity is not the same as resolver or Web support.
                    # validate.py also calls resolve(), so check the exact core
                    # schema separately for this fixture.
                    subprocess.run([sys.executable, "-c",
                                    "from validate import DEFAULT_DODGE, validate_file; "
                                    "validate_file(DEFAULT_DODGE, 'dodge.schema.v0.2.1.json')"],
                                   cwd=workspace / EXAMPLE, check=True)
                    print("PASS core schema accepts absent behaviors", flush=True)
                else:
                    subprocess.run([sys.executable, str(workspace / EXAMPLE / "validate.py")],
                                   cwd=workspace, check=True)
            resolved_path = workspace / "resolved.json"
            resolve_command = [sys.executable, str(workspace / EXAMPLE / "resolve.py"),
                               "--out", str(resolved_path)]
            if mode == "missing-behaviors":
                # Reproduce the pinned resolver failure without modifying it.
                failure = subprocess.run(resolve_command, cwd=workspace, text=True, capture_output=True)
                assert failure.returncode != 0, "Pinned resolver unexpectedly accepted missing behaviors"
                assert failure.stderr.rstrip().endswith("KeyError: 'behaviors'"), failure.stderr
                assert not resolved_path.exists()
                print("PASS reproduced pinned resolver KeyError: 'behaviors'", flush=True)
                # Synthetic negative input for the browser defense, NOT output
                # from this resolver (which cannot resolve the omitted property).
                assert baseline_resolved is not None
                resolved = dict(baseline_resolved)
                del resolved["behaviors"]
                resolved["document_sha256"] = hashlib.sha256(document.read_bytes()).hexdigest()
                resolved_path.write_text(json.dumps(resolved, ensure_ascii=False) + "\n", encoding="utf-8")
                print("Prepared synthetic missing-behaviors payload for Web rejection", flush=True)
            else:
                subprocess.run(resolve_command, cwd=workspace, check=True)
                resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
            assert len(resolved["cards"]) == 52
            if baseline_cards is None:
                baseline_cards = resolved["cards"]
                baseline_resolved = resolved
            assert resolved["cards"] == baseline_cards
            # A disposable, distinct build identifier, never a production release SHA.
            source_id = f"{index + 1:012x}" + "a" * 28
            command = [sys.executable, str(workspace / BUILDER), "--source-sha", source_id]
            result = subprocess.run(command, cwd=workspace, text=True, capture_output=True)
            public = workspace / "examples"
            if diagnostic:
                assert result.returncode != 0, mode + " unexpectedly built"
                assert diagnostic in result.stderr, (mode, result.stderr)
                if mode == "missing-behaviors":
                    assert result.returncode == 1, result.returncode
                    assert "Traceback" not in result.stderr and "KeyError" not in result.stderr, result.stderr
                assert not public.exists(), mode + " wrote artifacts before rejection"
                print("PASS builder rejected", mode, flush=True)
                continue
            assert result.returncode == 0, result.stderr
            output = public / "standard-52-card-deck/builds" / source_id[:12]
            built_model = json.loads((output / "resolved.json").read_text(encoding="utf-8"))
            assert built_model == {**resolved, "dodge_source_sha": source_id}
            shutil.copyfile(output / "resolved.json", resolved_path)
            shutil.copyfile(output / "build.json", workspace / "build.json")
            app = output / "app.js"
            assert app.read_bytes() == (ROOT / APP).read_bytes()
            if baseline_app is None:
                baseline_app = app
            assert app.read_bytes() == baseline_app.read_bytes()
            meta = json.loads((output / "build.json").read_text(encoding="utf-8"))
            assert meta["source_sha"] == source_id
            assert meta["resolved_model_sha256"] == hashlib.sha256(resolved_path.read_bytes()).hexdigest()
            assert meta["targets"]["web"]["status"] == "implemented"
            print("PASS builder", mode, flush=True)
        assert (ROOT / EXAMPLE / DOCUMENT).read_bytes() == source_bytes
        assert (ROOT / catalog_path).read_bytes() == catalog_bytes
        print("Source unchanged; schema validation " + ("SKIPPED (source subset)" if skip_schema else "passed"), flush=True)
        subprocess.run(["node", str(HARNESS), str(runtime_override or baseline_app), str(fixtures)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-schema", action="store_true", help="source-subset testing only; do not claim schema validation")
    parser.add_argument("--runtime-override", type=Path, help="exercise regressions against a historical JS file")
    args = parser.parse_args()
    run(args.skip_schema, args.runtime_override.resolve() if args.runtime_override else None)
