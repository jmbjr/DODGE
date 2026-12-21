#!/usr/bin/env python3
"""Build immutable DODGE Example Hub artifacts from the Standard 52 resolver."""
from __future__ import annotations
import argparse,hashlib,importlib.util,json
from pathlib import Path
from reportlab.lib.colors import HexColor,black,red,white
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen.canvas import Canvas
ROOT=Path(__file__).resolve().parents[1]
EXAMPLE=ROOT/"draft"/"v0.2.1"/"examples"/"standard-52-card-deck"
PUBLIC=ROOT/"examples"; GAME_ID="standard-52-card-deck"
STUDY=EXAMPLE.parent/"eight-card-study"
STUDY_ID="eight-card-study"
WEB_FORMAT="dodge-example-web-deck.v1"
PIP_LAYOUTS={
    2:[(.5,.72,0),(.5,.28,180)],3:[(.5,.74,0),(.5,.5,0),(.5,.26,180)],
    4:[(.3,.72,0),(.7,.72,0),(.3,.28,180),(.7,.28,180)],
    5:[(.3,.72,0),(.7,.72,0),(.5,.5,0),(.3,.28,180),(.7,.28,180)],
    6:[(.3,.74,0),(.7,.74,0),(.3,.5,0),(.7,.5,0),(.3,.26,180),(.7,.26,180)],
    7:[(.3,.76,0),(.7,.76,0),(.5,.63,0),(.3,.5,0),(.7,.5,0),(.3,.24,180),(.7,.24,180)],
    8:[(.3,.76,0),(.7,.76,0),(.5,.63,0),(.3,.5,0),(.7,.5,0),(.5,.37,180),(.3,.24,180),(.7,.24,180)],
    9:[(.3,.78,0),(.7,.78,0),(.3,.60,0),(.7,.60,0),(.5,.5,0),(.3,.40,180),(.7,.40,180),(.3,.22,180),(.7,.22,180)],
    10:[(.3,.79,0),(.7,.79,0),(.5,.69,0),(.3,.59,0),(.7,.59,0),(.3,.41,180),(.7,.41,180),(.5,.31,180),(.3,.21,180),(.7,.21,180)],
}
def load_resolver():
    spec=importlib.util.spec_from_file_location("standard_52_resolver",EXAMPLE/"resolve.py"); module=importlib.util.module_from_spec(spec); assert spec.loader; spec.loader.exec_module(module); return module
def write_json(path,value): path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
def draw_card(c,card,x,y):
    width,height=2.5*inch,3.5*inch; color=red if card["color"]=="red" else black
    c.setStrokeColor(HexColor("#252936"));c.setLineWidth(.8);c.roundRect(x,y,width,height,8,stroke=1,fill=0);c.setFillColor(color)
    c.setFont("Helvetica-Bold",22);c.drawString(x+12,y+height-28,card["rank_label"]);c.setFont("Helvetica",22);c.drawString(x+13,y+height-52,card["suit_symbol"])
    rank=card["rank_order"]
    if rank==1:
        c.setFont("Helvetica-Bold",58);c.drawCentredString(x+width/2,y+height/2-20,card["suit_symbol"])
    elif rank<=10:
        c.setFont("Helvetica-Bold",32)
        for px,py,rotation in PIP_LAYOUTS[rank]:
            c.saveState();c.translate(x+px*width,y+py*height);c.rotate(rotation);c.drawCentredString(0,-11,card["suit_symbol"]);c.restoreState()
    else:
        c.setFont("Helvetica-Bold",54);c.drawCentredString(x+width/2,y+height/2+2,card["rank_label"]);c.setFont("Helvetica-Bold",25);c.drawCentredString(x+width/2,y+height/2-30,card["suit_symbol"])
    c.saveState();c.translate(x+width-12,y+30);c.rotate(180);c.setFont("Helvetica-Bold",22);c.drawString(0,0,card["rank_label"]);c.setFont("Helvetica",22);c.drawString(1,-24,card["suit_symbol"]);c.restoreState()
def draw_back(c,x,y):
    width,height=2.5*inch,3.5*inch;c.setFillColor(HexColor("#171923"));c.setStrokeColor(HexColor("#252936"));c.roundRect(x,y,width,height,8,stroke=1,fill=1);c.setFillColor(white);c.setFont("Helvetica-Bold",18);c.drawCentredString(x+width/2,y+height/2+8,"DODGE");c.setFont("Helvetica",8);c.drawCentredString(x+width/2,y+height/2-10,"STANDARD 52")
def build_pdf(path,resolved,source_sha):
    path.parent.mkdir(parents=True,exist_ok=True);c=Canvas(str(path),pagesize=letter,pageCompression=1,invariant=1);c.setTitle("DODGE Standard 52-card deck PnP");c.setAuthor("DODGE Example Hub")
    positions=((.55*inch,4.15*inch),(3.05*inch,4.15*inch),(5.55*inch,4.15*inch),(.55*inch,.55*inch),(3.05*inch,.55*inch),(5.55*inch,.55*inch))
    cards=resolved["cards"]
    for sheet,start in enumerate(range(0,len(cards),6),1):
        chunk=cards[start:start+6]
        for slot,card in enumerate(chunk):draw_card(c,card,*positions[slot])
        c.setFillColor(HexColor("#596174"));c.setFont("Helvetica",5);c.drawString(.55*inch,.25*inch,f"DODGE source {source_sha} · front sheet {sheet}/9");c.showPage()
        for slot in range(len(chunk)):draw_back(c,*positions[slot])
        c.setFillColor(HexColor("#596174"));c.setFont("Helvetica",5);c.drawString(.55*inch,.25*inch,f"DODGE source {source_sha} · back sheet {sheet}/9");c.showPage()
    c.save()
def web_policy(behaviors):
    """Classify the shared deck example, not general DODGE validity."""
    if not isinstance(behaviors, list):
        raise ValueError("Expected a list of deck behaviors.")
    by_type = {}
    for behavior in behaviors:
        if not isinstance(behavior, dict):
            raise ValueError("Invalid deck behavior.")
        kind = behavior.get("type")
        if kind not in ("draw", "shuffle"):
            raise ValueError(f"Unsupported deck behavior: {kind}")
        if kind in by_type:
            raise ValueError(f"Duplicate deck behavior: {kind}")
        allowed = {"type", "replacement", "destination"} if kind == "draw" else {"type"}
        if behavior.keys() - allowed:
            raise ValueError(f"Unsupported options for {kind}.")
        by_type[kind] = behavior
    draw = by_type.get("draw")
    if draw is None:
        raise ValueError("The example requires a declared draw.")
    if draw.get("replacement") is not False:
        raise ValueError("Draw requires replacement: false; replacement is unsupported.")
    if draw.get("destination") != "player-hand":
        raise ValueError(f"Unsupported draw destination: {draw.get('destination')}")
    declared = (["shuffle"] if "shuffle" in by_type else []) + ["draw-without-replacement"]
    demo = ["discard", "reset-declared-order"]
    return {
        "declared_operations": declared,
        "demo_controls": demo,
        "executable_semantics": declared + demo,
        "destination_binding": {"destination": draw["destination"], "owner": "demo-session", "slot": "drawn"},
        "unsupported_semantics": ["draw with replacement", "other draw destinations", "player-owned hands",
                                  "game setup", "turn structure", "scoring", "win conditions"],
    }

def web_export(resolved, source_sha, *, selection_sha256=None):
    """Project an already resolved deck; does not replace validation or web_policy."""
    lineage = resolved.get("lineage")
    if lineage is None:
        identity = {"kind": "document-collection", "id": resolved["deck_ref"],
                    "sha256": resolved["document_sha256"]}
        document = {"id": resolved["document_id"], "sha256": resolved["document_sha256"],
                    "collection": resolved["deck_ref"], "scene": resolved["scene_ref"]}
        catalog = resolved["catalog"]
    else:
        if not selection_sha256:
            raise ValueError("Derivative selection hash required")
        identity = {"kind": "study-selection", "id": resolved["study_id"], "sha256": selection_sha256}
        document = {"id": lineage["base_document"], "sha256": lineage["base_document_sha256"],
                    "collection": lineage["base_collection"], "revision": lineage["base_revision"]}
        catalog = lineage["catalog"]
    cards = [{**card, "source_ref": card.get("source_ref", "cards:" + card["id"]),
              "source_position": card.get("source_position", card["position"])}
             for card in resolved["cards"]]
    payload = {"format": WEB_FORMAT, "dodge_version": resolved["dodge_version"],
               "dodge_source_sha": source_sha, "identity": identity,
               "provenance": {"document": document, "catalog": catalog, "lineage": lineage},
               "component": resolved["component"], "card_back": resolved["card_back"], "cards": cards}
    if "behaviors" in resolved:
        payload["behaviors"] = resolved["behaviors"]
    return payload


def study_candidate(source_sha):
    """Independently validate the pinned selection; report parent drift explicitly."""
    spec = importlib.util.spec_from_file_location("eight_card_study", STUDY/"study.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(module)
    # CI and Phase 2A intentionally change parent bytes. Never repin implicitly.
    raw = (EXAMPLE/"resolve.py").read_bytes()
    if hashlib.sha1(b"blob %d" % len(raw) + bytes([0]) + raw).hexdigest() != "6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be":
        raise ValueError("Pinned Standard 52 resolver mismatch; coordinated migration required")
    if (module.digest(EXAMPLE/module.DOCUMENT) != module.PIN["base_document_sha256"] or
            module.digest(EXAMPLE/module.CATALOG) != module.PIN["catalog"]["sha256"]):
        return None, "Eight-card study unavailable: the parent document or catalog differs from its accepted pin. Review the selection before rebasing it."
    neutral = module.resolve()
    policy = web_policy(neutral.get("behaviors"))
    payload = web_export(neutral, source_sha, selection_sha256=module.digest(STUDY/"selection.json"))
    return (neutral, payload, policy), None


def app_html(source_sha, *, study=False, count=52):
    short = source_sha[:12]
    title = "Eight-card study" if study else "Standard 52"
    lead = ("Predict how many of the eight selected cards remain after a draw."
            if study else "When the deck is ready, start in the original order and follow the draw and discard instructions below.")
    study_lesson = """<p>Choose <strong>Draw</strong>. Check seven remain and the ace of clubs is in the middle.</p>
      <p>Choose <strong>Reset deck</strong>. Check that all eight are back.</p>
      <p>The recipe is A♣, 2♣, Q♣, K♣, A♥, 2♥, Q♥, K♥. Try the full deck in another tab; each has its own pile.</p>
      <p><strong>Paper exercise only:</strong> imagine the ace and king belong to two players. Would the winner change if aces were low? This demo does not decide a winner.</p>"""
    study_source = f"""<p>The <a href="https://github.com/jmbjr/DODGE/blob/{source_sha}/draft/v0.2.1/examples/eight-card-study/selection.json">selection recipe</a> references original cards without changing them. The <a href="./resolved.json">resolved study</a> preserves their source positions. No derivative print or TTS export is provided.</p>"""
    lesson = study_lesson if study else """<p>Choose <strong>Draw</strong>, then <strong>Discard drawn</strong>, then <strong>Draw</strong> again. Leave both cards on the table.</p>
      <p class="eyebrow">Your design choice</p>
      <h2>Does the ace beat the two?</h2>
      <p>After those three clicks, the ace of clubs is on the discard pile and the two of clubs is in the middle. Imagine they belong to two players.</p>
      <p><strong>Aces high?</strong> The ace wins. <strong>Aces low?</strong> The two wins. You just changed the outcome without changing either card.</p>
      <p>This demo moves cards. You decide who wins. To make our own game of War we could reuse these cards, deal two piles and add rules for rank, ties, collecting cards and ending the game.</p>
      <p>Reset deck restores all 52 cards to their starting order.</p>"""
    provenance = study_source if study else f"""<p>The <a href="https://github.com/jmbjr/DODGE/blob/{source_sha}/draft/v0.2.1/examples/standard-52-card-deck/data/standard-52-card-catalog.json">card list</a> identifies each card. The <a href="https://github.com/jmbjr/DODGE/blob/{source_sha}/draft/v0.2.1/examples/standard-52-card-deck/standard-52-card-deck.dodge.json">DODGE document</a> puts them in a deck. The browser and the <a href="../../downloads/standard-52-card-deck-pnp-{short}.pdf">printable PDF</a> both use the <a href="./resolved.json">same assembled deck</a>.</p>
      <p>Find the ace of clubs below and on the first printed sheet. Its position tells you where it starts. Its strength depends on the game you design.</p>"""
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{title} · DODGE Example</title>
  <link rel="stylesheet" href="../../../../hub.css">
</head>
<body>
  <nav class="top"><a href="../../../../">← Example Hub</a><span>Component example</span></nav>
  <main class="game-shell deck-lesson">
    <header class="hero compact">
      <p class="eyebrow">DODGE · A one-minute experiment</p>
      <h1>{title}</h1>
      <p>{lead}</p>
    </header>
    <section class="table" aria-label="Card table">
      <div><h2>Deck <span id="deckCount"></span></h2><div id="deck" class="deck-stack"></div></div>
      <div><h2>Drawn card (demo slot)</h2><div id="drawn" class="card-slot"></div></div>
      <div><h2>Discard <span id="discardCount"></span></h2><div id="discard" class="card-slot"></div></div>
    </section>
    <div class="controls">
      <button id="draw" disabled>Draw</button>
      <button id="discardButton" disabled>Discard drawn</button>
      <button id="shuffle" disabled>Shuffle</button>
      <button id="reset" class="quiet-button" disabled>Reset deck</button>
    </div>
    <p id="hint" role="status">Loading the deck…</p>
    <p id="support">Checking declared operations…</p>
    <section id="lesson" hidden>
      {lesson}
      <details id="shuffleLesson" hidden>
        <summary>Try a shuffle</summary>
        <p>Shuffle mixes only the cards left in the deck. Your drawn card and the discard stay put. Discard the middle card and draw again to see what comes next.</p>
      </details>
    </section>
    <section>
      <h2>Where does DODGE come in?</h2>
      {provenance}
      <p><a href="./web.json">Web input and provenance</a> · <a href="../../../../start-with-a-deck.html">Start with a deck</a></p>
      <details>
        <summary>Build details · DODGE 0.2.1 · {short}</summary>
        <div id="identity" class="facts"></div>
        <p>See the operation summary above for this build's Web capabilities. No automatic deal, turns, scoring or win conditions are included.</p>
      </details>
    </section>
    <section>
      <h2>All {count} cards</h2>
      <p>This reference stays in its original order. The deck count above tells you how many cards are left to draw.</p>
      <div id="inventory" class="inventory"></div>
    </section>
  </main>
  <script type="module" src="./app.js"></script>
</body>
</html>'''

def publish_study(candidate, diagnostic, source_sha):
    entry = {"id": STUDY_ID, "title": "Eight-card study", "classification": "component-example",
             "summary": diagnostic or "Try eight selected cards from Standard 52. Draw, check the count, and reset.",
             "status": "unavailable" if diagnostic else "available"}
    if diagnostic:
        print(diagnostic)
        return entry
    neutral, payload, policy = candidate
    short = source_sha[:12]
    directory = PUBLIC/STUDY_ID/"builds"/short
    write_json(directory/"resolved.json", neutral)
    write_json(directory/"web.json", payload)
    (directory/"index.html").write_text(app_html(source_sha, study=True, count=len(payload["cards"])), encoding="utf-8")
    (directory/"app.js").write_bytes((ROOT/"hub-src"/"standard-52-app.js").read_bytes())
    path = f"./builds/{short}/index.html"
    meta = {"format": "dodge-example-build.v1", "game_id": STUDY_ID, "classification": "component-example",
            "source_sha": source_sha, "short_sha": short, "dodge_version": payload["dodge_version"],
            "dodge_source_sha": source_sha, "identity": payload["identity"], "provenance": payload["provenance"],
            "resolved_model_sha256": hashlib.sha256((directory/"resolved.json").read_bytes()).hexdigest(),
            "web_payload_sha256": hashlib.sha256((directory/"web.json").read_bytes()).hexdigest(),
            "web_format": WEB_FORMAT, "targets": {"web": {"status": "implemented", "url": path}}, **policy}
    write_json(directory/"build.json", meta)
    versions_path = PUBLIC/STUDY_ID/"versions.json"
    try:
        versions = json.loads(versions_path.read_text()).get("versions", [])
    except FileNotFoundError:
        versions = []
    versions = [v for v in versions if v.get("source_sha") != source_sha]
    versions.insert(0, {"source_sha": source_sha, "short_sha": short, "label": f"Build {short}", "path": path})
    write_json(versions_path, {"format": "dodge-example-versions.v1", "current": source_sha, "versions": versions})
    write_json(PUBLIC/STUDY_ID/"latest.json", meta)
    latest = f"./examples/{STUDY_ID}/builds/{short}/index.html"
    entry.update({"dodge_version": payload["dodge_version"], "dodge_source_sha": source_sha,
                  "latest": latest, "versions": f"./examples/{STUDY_ID}/versions.json",
                  "targets": {"web": {"status": "implemented", "url": latest}}})
    return entry


def build(source_sha):
    if len(source_sha)<12:raise SystemExit("--source-sha must contain at least 12 hexadecimal characters")
    short=source_sha[:12]
    resolver = load_resolver()
    try:
        resolved = resolver.resolve()
    except KeyError as error:
        # The pinned Standard 52 resolver reads deck["behaviors"] after its
        # inventory checks. The property is optional in DODGE 0.2.1.
        # Translate only this known boundary failure; do not default behavior
        # or swallow unrelated resolver errors. Preserve the pin used by #48.
        if error.args != ("behaviors",):
            raise
        raise SystemExit("Cannot build Standard 52 Web example: No deck behaviors declared; the Web example requires a declared draw.") from None
    try:
        web = web_policy(resolved.get("behaviors"))
    except ValueError as error:
        raise SystemExit(f"Cannot build Standard 52 Web example: {error}") from error
    payload = web_export(resolved, source_sha)
    try:
        candidate, diagnostic = study_candidate(source_sha)
    except ValueError as error:
        raise SystemExit(f"Cannot build eight-card Web example: {error}") from error
    resolved["dodge_source_sha"]=source_sha;build_dir=PUBLIC/GAME_ID/"builds"/short;build_dir.mkdir(parents=True,exist_ok=True)
    write_json(build_dir/"resolved.json",resolved);write_json(build_dir/"web.json",payload);(build_dir/"index.html").write_text(app_html(source_sha,count=len(payload["cards"])),encoding="utf-8");(build_dir/"app.js").write_bytes((ROOT/"hub-src"/"standard-52-app.js").read_bytes())
    pdf_name=f"standard-52-card-deck-pnp-{short}.pdf";pdf_path=PUBLIC/GAME_ID/"downloads"/pdf_name;build_pdf(pdf_path,resolved,source_sha);pdf_sha=hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    tts_name=f"standard-52-card-deck-tts-{short}.json";tts_path=PUBLIC/GAME_ID/"downloads"/tts_name;write_json(tts_path,{"status":"placeholder","message":"The shared TTS adapter is not yet converged. This file reserves the target without claiming a playable package.","source_sha":source_sha,"dodge_document_sha256":resolved["document_sha256"],"catalog_sha256":resolved["catalog"]["sha256"],"ordered_card_ids":[c["id"] for c in resolved["cards"]]});tts_sha=hashlib.sha256(tts_path.read_bytes()).hexdigest()
    build_meta={"format":"dodge-example-build.v1","game_id":GAME_ID,"classification":"component-example","source_sha":source_sha,"short_sha":short,"dodge_version":resolved["dodge_version"],"dodge_source_sha":source_sha,"dodge_document_sha256":resolved["document_sha256"],"catalog_sha256":resolved["catalog"]["sha256"],"resolved_model_sha256":hashlib.sha256((build_dir/"resolved.json").read_bytes()).hexdigest(),"targets":{"web":{"status":"implemented","url":f"./builds/{short}/index.html"},"pnp":{"status":"implemented","url":f"./downloads/{pdf_name}","sha256":pdf_sha},"tts":{"status":"placeholder","url":f"./downloads/{tts_name}","sha256":tts_sha}},**web}
    build_meta["web_format"] = WEB_FORMAT
    build_meta["web_payload_sha256"] = hashlib.sha256((build_dir/"web.json").read_bytes()).hexdigest()
    write_json(build_dir/"build.json",build_meta);versions_path=PUBLIC/GAME_ID/"versions.json"
    try:versions=json.loads(versions_path.read_text()).get("versions",[])
    except FileNotFoundError:versions=[]
    versions=[v for v in versions if v.get("source_sha")!=source_sha];versions.insert(0,{"source_sha":source_sha,"short_sha":short,"label":f"Build {short}","path":f"./builds/{short}/index.html"});write_json(versions_path,{"format":"dodge-example-versions.v1","current":source_sha,"versions":versions});write_json(PUBLIC/GAME_ID/"latest.json",build_meta)
    hub_targets={"web":{"status":"implemented","url":f"./examples/{GAME_ID}/builds/{short}/index.html"},"pnp":{"status":"implemented","url":f"./examples/{GAME_ID}/downloads/{pdf_name}"},"tts":{"status":"placeholder","url":f"./examples/{GAME_ID}/downloads/{tts_name}"}}
    entries=[{"id":GAME_ID,"title":"Standard 52-card deck","classification":"component-example","summary":"Draw an ace and a two. Decide which wins, then find the same cards on the printable sheet.","dodge_version":"0.2.1","dodge_source_sha":source_sha,"status":"available","latest":f"./examples/{GAME_ID}/builds/{short}/index.html","versions":f"./examples/{GAME_ID}/versions.json","targets":hub_targets},{"id":"asymmetric-starter-decks","title":"Asymmetric starter decks","classification":"example-game","summary":"Multiple named decks assembled from one catalog.","status":"planned"},{"id":"equipment-requirements","title":"Equipment & requirements","classification":"example-game","summary":"A tiny playable example for equipment, modifiers, choices, and waivers.","status":"planned"},{"id":"locations-search","title":"Locations & search","classification":"example-game","summary":"A small room graph with entry, search, access, and temporary effects.","status":"planned"},{"id":"digitropolis","title":"Digitropolis","classification":"example-game","summary":"Federated richer card, stat, and icon example.","status":"planned-federated"},{"id":"wretched-demesne","title":"Wretched Demesne","classification":"example-game","summary":"Federated advanced DODGE implementation and convergence reference.","status":"planned-federated"},{"id":"rule-vocabulary","title":"Rule vocabulary fixtures","classification":"specification-lab","summary":"Validated conformance fixtures; not presented as finished games.","status":"available","latest":"./draft/v0.2.1/examples/"}]
    entries.insert(1, publish_study(candidate, diagnostic, source_sha))
    write_json(PUBLIC/"catalog.json",{"format":"dodge-example-hub.v1","current_source_sha":source_sha,"entries":entries});print(f"built {GAME_ID} {short}: 52 cards, Web, PnP, TTS placeholder")
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-sha",required=True);build(p.parse_args().source_sha)
if __name__=="__main__":main()
