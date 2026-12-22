// Execute the real Web module with independent mock DOM sessions and resolved fixtures.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const [appPath, fixtureRoot] = process.argv.slice(2);
const app = readFileSync(appPath);
const read = (mode, file) => JSON.parse(readFileSync(fixtureRoot + "/" + mode + "/" + file, "utf8"));
const controls = ["draw", "discardButton", "shuffle", "reset"];
let session = 0;
let failed = 0;

async function open(mode, mutate = () => {}) {
  const model = read(mode, "web.json");
  mutate(model);
  const original = JSON.stringify(model);
  const nodes = new Map();
  function element() {
    return {disabled: true, hidden: true, dataset: {}, children: [], textContent: "", innerHTML: "",
      append(...children) { this.children.push(...children); },
      replaceChildren(...children) { this.children = children; }};
  }
  const $ = id => {
    if (!nodes.has(id)) nodes.set(id, element());
    return nodes.get(id);
  };
  const document = {getElementById: $, createElement: element, head: element()};
  const window = {matchMedia: () => ({matches: false, addEventListener() {}})};
  const activate = () => {
    globalThis.document = document;
    globalThis.window = window;
    globalThis.fetch = async url => { assert.equal(url, "./web.json"); return {ok: true, json: async () => model}; };
  };
  activate();
  await import("data:text/javascript;base64," + app.toString("base64") + "#" + session++);
  const title = id => $(id).children[0]?.title ?? null;
  const snapshot = () => [$("deckCount").textContent, $("discardCount").textContent,
    title("drawn"), title("discard"), $("inventory").children.map(card => card.title)];
  const invoke = id => { activate(); $(id).onclick?.(); }; // deliberately bypass disabled UI to exercise handler guards
  const unchanged = action => {
    const before = snapshot();
    action();
    assert.deepEqual(snapshot(), before);
  };
  return {$, title, snapshot, invoke, unchanged, model, original};
}

async function check(name, run) {
  try { await run(); console.log("PASS " + name); }
  catch (error) { failed++; console.error("FAIL " + name + ": " + error.message); }
}

const originalRandom = Math.random;
Math.random = () => 0;
try {
  await check("baseline guided sequence, ownership, guards, shuffle, reset and exhaustion", async () => {
    const a = await open("baseline");
    const {$, title, invoke, unchanged, snapshot, model, original} = a;
    const meta = read("baseline", "build.json");
    assert.deepEqual(meta.declared_operations, ["shuffle", "draw-without-replacement"]);
    assert.deepEqual(meta.demo_controls, ["discard", "reset-declared-order"]);
    assert.deepEqual(meta.executable_semantics, [...meta.declared_operations, ...meta.demo_controls]);
    assert.deepEqual($("drawn").dataset, {owner: meta.destination_binding.owner, destination: meta.destination_binding.destination});
    assert.equal(meta.destination_binding.slot, "drawn");
    assert.equal($("shuffleLesson").hidden, false);
    assert.equal($("lesson").hidden, false);
    assert.match($("support").textContent, /demo controls/);
    assert.equal($("deckCount").textContent, "(52)");
    assert.equal($("inventory").children.length, 52);
    assert.equal($("discardButton").disabled, true);
    unchanged(() => invoke("discardButton"));
    invoke("draw");
    assert.deepEqual(snapshot().slice(0,4), ["(51)", "(0)", "Ace of Clubs", null]);
    assert.equal($("draw").disabled, true);
    unchanged(() => invoke("draw"));
    invoke("discardButton");
    invoke("draw");
    assert.deepEqual(snapshot().slice(0,4), ["(50)", "(1)", "2 of Clubs", "Ace of Clubs"]);
    const beforeShuffle = snapshot();
    assert.equal($("shuffle").disabled, false);
    invoke("shuffle");
    assert.deepEqual(snapshot(), beforeShuffle);
    invoke("discardButton");
    invoke("draw");
    assert.equal(title("drawn"), "4 of Clubs");
    invoke("reset");
    assert.deepEqual(snapshot().slice(0,4), ["(52)", "(0)", null, null]);
    const seen = [];
    for (let remaining = 52; remaining > 0; remaining--) {
      assert.equal($("draw").disabled, false);
      invoke("draw");
      seen.push(title("drawn"));
      assert.equal($("deckCount").textContent, "(" + (remaining - 1) + ")");
      if (remaining <= 2) { assert.equal($("shuffle").disabled, true); unchanged(() => invoke("shuffle")); }
      invoke("discardButton");
    }
    assert.deepEqual(seen, model.cards.map(card => card.name));
    assert.equal(new Set(seen).size, 52);
    assert.equal($("draw").disabled, true);
    assert.equal($("discardCount").textContent, "(52)");
    unchanged(() => invoke("draw"));
    unchanged(() => invoke("discardButton"));
    invoke("reset");
    invoke("draw");
    assert.equal(title("drawn"), "Ace of Clubs");
    assert.equal(JSON.stringify(model), original);
    const b = await open("baseline");
    assert.deepEqual(b.snapshot().slice(0,4), ["(52)", "(0)", null, null]);
    b.invoke("draw");
    b.invoke("discardButton");
    assert.deepEqual(a.snapshot().slice(0,4), ["(51)", "(0)", "Ace of Clubs", null]);
    a.invoke("reset");
    assert.deepEqual(a.snapshot().slice(0,4), ["(52)", "(0)", null, null]);
    assert.deepEqual(b.snapshot().slice(0,4), ["(51)", "(1)", null, "Ace of Clubs"]);
  });

  await check("shuffle omission changes capability, controls and next card", async () => {
    const {$, invoke, unchanged, title} = await open("no-shuffle");
    const meta = read("no-shuffle", "build.json");
    assert.deepEqual(meta.declared_operations, ["draw-without-replacement"]);
    assert.equal(meta.executable_semantics.includes("shuffle"), false);
    assert.equal($("shuffle").disabled, true);
    assert.equal($("shuffleLesson").hidden, true);
    assert.match($("support").textContent, /Shuffle is not declared/);
    invoke("draw"); invoke("discardButton"); invoke("draw");
    unchanged(() => invoke("shuffle"));
    invoke("discardButton"); invoke("draw");
    assert.equal(title("drawn"), "3 of Clubs");
    invoke("reset");
    assert.equal($("shuffle").disabled, true);
  });

  await check("cross-deck state, destination, reset and exhaustion", async () => {
    const a = await open("baseline"), b = await open("derived"), c = await open("derived");
    a.invoke("draw"); b.invoke("draw");
    assert.deepEqual(a.snapshot().slice(0,4), ["(51)", "(0)", "Ace of Clubs", null]);
    assert.deepEqual(b.snapshot().slice(0,4), ["(7)", "(0)", "Ace of Clubs", null]);
    assert.deepEqual(b.$("drawn").dataset, {owner:"demo-session", destination:"player-hand"});
    assert.equal(c.$("deckCount").textContent, "(8)");
    b.unchanged(() => b.invoke("draw"));
    b.invoke("discardButton"); b.invoke("draw"); b.invoke("shuffle");
    b.invoke("discardButton"); b.invoke("draw");
    assert.equal(b.title("drawn"), "King of Clubs");
    b.invoke("reset");
    assert.equal(b.$("deckCount").textContent, "(8)");
    assert.equal(a.$("deckCount").textContent, "(51)");
    const seen = [];
    for (let i = 0; i < 8; i++) {
      b.invoke("draw"); seen.push(b.title("drawn")); b.invoke("discardButton");
    }
    assert.deepEqual(seen, b.model.cards.map(x => x.name));
    assert.equal(b.$("deckCount").textContent, "(0)");
    b.unchanged(() => b.invoke("draw"));
    b.invoke("reset");
    assert.equal(b.$("deckCount").textContent, "(8)");
    assert.equal(b.$("discardCount").textContent, "(0)");
    assert.equal(c.$("deckCount").textContent, "(8)");
    assert.equal(JSON.stringify(b.model), b.original);
  });
  await check("derivative target perturbation and rejection", async () => {
    const a = await open("derived-no-shuffle");
    assert.equal(a.$("shuffle").disabled, true);
    a.invoke("draw"); a.invoke("discardButton"); a.invoke("draw");
    a.unchanged(() => a.invoke("shuffle"));
    a.invoke("discardButton"); a.invoke("draw");
    assert.equal(a.title("drawn"), "Queen of Clubs");
    for (const [name, expected] of [["derived-replacement", /replacement is unsupported/],
                                    ["derived-format", /Unsupported Web deck format/]]) {
      const b = await open(name);
      assert.match(b.$("hint").textContent, expected);
      assert.equal(b.$("inventory").children.length, 0);
      for (const control of controls) {
        assert.equal(b.$(control).disabled, true);
        assert.equal(b.$(control).onclick, undefined);
      }
    }
  });

  // Mutate exactly one field in a fresh copy of the actual generated fixture.
  const malformed = [
    ["numeric identity digest", m => { m.identity.sha256 = 42; }, /identity\.sha256/],
    ["missing name", m => { delete m.cards[0].name; }, /cards\[0\]\.name/],
    ["blank name", m => { m.cards[0].name = " "; }, /cards\[0\]\.name/],
    ["identity kind", m => { m.identity.kind = "unknown"; }, /identity\.kind/],
    ["identity id", m => { m.identity.id = 42; }, /identity\.id/],
    ["document digest", m => { m.provenance.document.sha256 = "not-a-hash"; }, /provenance\.document\.sha256/],
    ["document id", m => { delete m.provenance.document.id; }, /provenance\.document\.id/],
    ["document collection", m => { m.provenance.document.collection = ""; }, /provenance\.document\.collection/],
    ["catalog digest", m => { m.provenance.catalog.sha256 = 42; }, /provenance\.catalog\.sha256/],
    ["catalog id", m => { m.provenance.catalog.id = ""; }, /provenance\.catalog\.id/],
    ["catalog version", m => { delete m.provenance.catalog.version; }, /provenance\.catalog\.version/],
    ["build revision", m => { delete m.dodge_source_sha; }, /dodge_source_sha/],
    ["rank label", m => { delete m.cards[0].rank_label; }, /cards\[0\]\.rank_label/],
    ["suit symbol", m => { m.cards[0].suit_symbol = 42; }, /cards\[0\]\.suit_symbol/],
    ["color", m => { m.cards[0].color = "blue"; }, /cards\[0\]\.color/],
    ["rank order", m => { m.cards[0].rank_order = 0; }, /cards\[0\]\.rank_order/],
    ["blank card id", m => { m.cards[0].id = ""; }, /cards\[0\]\.id/],
    ["rank", m => { delete m.cards[0].rank; }, /cards\[0\]\.rank/],
    ["suit", m => { delete m.cards[0].suit; }, /cards\[0\]\.suit/],
    ["local position", m => { m.cards[0].position = 1; }, /cards\[0\]\.position/],
    ["source position", m => { m.cards[0].source_position = -1; }, /cards\[0\]\.source_position/],
    ["source reference", m => { m.cards[0].source_ref = "cards:wrong"; }, /cards\[0\]\.source_ref/],
  ];
  const lineageCases = [
    ["missing lineage", m => { delete m.provenance.lineage; }, /provenance\.lineage/],
    ["wrong lineage revision", m => { m.provenance.lineage.base_revision = "a".repeat(40); }, /revision/],
    ["wrong lineage selection", m => { m.provenance.lineage.selection[0] = "cards:wrong"; }, /cards\[0\]\.source_ref/],
  ];
  const rejectMalformed = async (mode, label, mutate, diagnostic) => {
    await check(mode + " malformed " + label + " rejected before initialization", async () => {
      const { $, snapshot, invoke, model, original } = await open(mode, mutate);
      assert.match($("hint").textContent, /Cannot play this deck:/);
      assert.match($("hint").textContent, diagnostic);
      assert.match($("support").textContent, /No executable operations available/);
      assert.equal($("lesson").hidden, true);
      assert.equal($("shuffleLesson").hidden, true);
      assert.deepEqual($("drawn").dataset, {});
      assert.equal($("identity").textContent, "");
      assert.deepEqual(snapshot(), ["", "", null, null, []]);
      for (const control of controls) {
        assert.equal($(control).disabled, true);
        assert.equal($(control).onclick, undefined);
        invoke(control);
      }
      assert.deepEqual(snapshot(), ["", "", null, null, []]);
      assert.equal(JSON.stringify(model), original);
    });
  };
  for (const mode of ["baseline", "derived"])
    for (const [label, mutate, diagnostic] of malformed)
      await rejectMalformed(mode, label, mutate, diagnostic);
  for (const [label, mutate, diagnostic] of lineageCases)
    await rejectMalformed("derived", label, mutate, diagnostic);
  await check("valid card display text is escaped, not interpreted as HTML", async () => {
    const a = await open("derived", m => { m.cards[0].rank_label = "<A>&"; });
    a.invoke("draw");
    assert.match(a.$("drawn").children[0].innerHTML, /&lt;A&gt;&amp;/);
    assert.equal(a.title("drawn"), "Ace of Clubs");
  });

  for (const [mode, diagnostic] of [
    ["replacement", /replacement is unsupported/],
    ["destination", /Unsupported draw destination/],
    ["missing-draw", /requires a declared draw/],
    ["duplicate-draw", /Duplicate deck behavior/],
    ["unknown-operation", /Unsupported deck behavior/],
    ["draw-options", /Unsupported options/],
    ["missing-replacement", /replacement is unsupported/],
    ["missing-behaviors", /No deck behaviors declared; the Web example requires a declared draw\./],
  ]) {
    await check(mode + " rejected before play", async () => {
      const {$, unchanged, invoke, model, original} = await open(mode);
      if (mode === "missing-behaviors") assert.equal(Object.hasOwn(model, "behaviors"), false);
      assert.match($("hint").textContent, diagnostic);
      assert.match($("support").textContent, /No executable operations/);
      assert.equal($("lesson").hidden, true);
      assert.equal($("drawn").dataset.owner, undefined);
      for (const control of controls) {
        assert.equal($(control).disabled, true);
        assert.equal($(control).onclick, undefined);
        unchanged(() => invoke(control));
      }
      assert.equal($("inventory").children.length, 0);
      assert.equal(JSON.stringify(model), original);
    });
  }
} finally { Math.random = originalRandom; }
if (failed) process.exitCode = 1;
