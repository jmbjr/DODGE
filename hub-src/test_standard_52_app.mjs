// Execute the real Web module with independent mock DOM sessions and resolved fixtures.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const [appPath, fixtureRoot] = process.argv.slice(2);
const app = readFileSync(appPath);
const read = (mode, file) => JSON.parse(readFileSync(fixtureRoot + "/" + mode + "/" + file, "utf8"));
const controls = ["draw", "discardButton", "shuffle", "reset"];
let session = 0;
let failed = 0;

async function open(mode) {
  const model = read(mode, "resolved.json");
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
    globalThis.fetch = async () => ({ok: true, json: async () => model});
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
