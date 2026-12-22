const pipStyles=document.createElement("link");pipStyles.rel="stylesheet";pipStyles.href="../../../../hub-pips.css";document.head.append(pipStyles);
const model = await fetch("./web.json").then(response => {
  if (!response.ok) throw new Error(`Web deck: ${response.status}`);
  return response.json();
}).catch(error => {
  document.getElementById("hint").textContent = "The deck could not load. Open the web example from the Example Hub and try again.";
  throw error;
});
// Example-local capability boundary, not a DODGE specification or player-hand model.
function webPolicy(behaviors) {
  if (behaviors === undefined)
    return {error: "No deck behaviors declared; the Web example requires a declared draw."};
  if (!Array.isArray(behaviors)) return {error: "Expected a list of deck behaviors."};
  const byType = new Map();
  for (const behavior of behaviors) {
    if (!behavior || typeof behavior !== "object" || Array.isArray(behavior))
      return {error: "Invalid deck behavior."};
    const {type} = behavior;
    if (type !== "draw" && type !== "shuffle")
      return {error: "Unsupported deck behavior: " + String(type)};
    if (byType.has(type)) return {error: "Duplicate deck behavior: " + type};
    const allowed = type === "draw" ? ["type", "replacement", "destination"] : ["type"];
    if (Object.keys(behavior).some(key => !allowed.includes(key)))
      return {error: "Unsupported options for " + type + "."};
    byType.set(type, behavior);
  }
  const draw = byType.get("draw");
  if (!draw) return {error: "The example requires a declared draw."};
  if (draw.replacement !== false)
    return {error: "Draw requires replacement: false; replacement is unsupported."};
  if (draw.destination !== "player-hand")
    return {error: "Unsupported draw destination: " + String(draw.destination)};
  return {shuffle: byType.has("shuffle"),
    binding: {destination: draw.destination, owner: "demo-session", slot: "drawn"}};
}
const $ = id => document.getElementById(id);
// Check the example-local transport boundary before any state or handlers exist.
// The source resolvers still own canonical membership, pin and digest verification.
const record = value => value !== null && typeof value === "object" && !Array.isArray(value);
const nonempty = value => typeof value === "string" && value.trim().length > 0;
const digest = value => typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
const revision = value => typeof value === "string" && /^[0-9a-f]{12,40}$/.test(value);
function envelopeError(value) {
  if (!record(value) || value.format !== "dodge-example-web-deck.v1")
    return "Unsupported Web deck format.";
  if (value.dodge_version !== "0.2.1")
    return "Unsupported dodge_version; expected 0.2.1.";
  if (!revision(value.dodge_source_sha))
    return "Invalid dodge_source_sha; expected a hexadecimal build revision.";
  const {identity, provenance, cards} = value;
  if (!record(identity) || !["document-collection", "study-selection"].includes(identity.kind))
    return "Invalid identity.kind; expected document-collection or study-selection.";
  if (!nonempty(identity.id)) return "Invalid identity.id; expected a nonempty string.";
  if (!digest(identity.sha256)) return "Invalid identity.sha256; expected a 64-character hexadecimal SHA-256.";
  if (!record(provenance)) return "Missing Web deck provenance.";
  const {document: source, catalog, lineage} = provenance;
  if (!record(source)) return "Missing provenance.document.";
  for (const field of ["id", "collection"])
    if (!nonempty(source[field])) return "Invalid provenance.document." + field + "; expected a nonempty string.";
  if (!digest(source.sha256)) return "Invalid provenance.document.sha256; expected a 64-character hexadecimal SHA-256.";
  if (!record(catalog)) return "Missing provenance.catalog.";
  for (const field of ["id", "version"])
    if (!nonempty(catalog[field])) return "Invalid provenance.catalog." + field + "; expected a nonempty string.";
  if (!digest(catalog.sha256)) return "Invalid provenance.catalog.sha256; expected a 64-character hexadecimal SHA-256.";
  if (identity.kind === "document-collection") {
    if (!nonempty(source.scene)) return "Invalid provenance.document.scene; expected a nonempty string.";
    if (lineage !== null || identity.id !== source.collection || identity.sha256 !== source.sha256)
      return "Invalid document-collection identity or provenance.lineage.";
  } else {
    if (!record(lineage)) return "Missing provenance.lineage for study-selection.";
    if (!revision(source.revision) || source.revision !== lineage.base_revision)
      return "Invalid provenance.document.revision or lineage.base_revision.";
    if (identity.id !== lineage.study_id || source.id !== lineage.base_document ||
        source.collection !== lineage.base_collection || source.sha256 !== lineage.base_document_sha256 ||
        !record(lineage.catalog) || catalog.id !== lineage.catalog.id ||
        catalog.version !== lineage.catalog.version || catalog.sha256 !== lineage.catalog.sha256)
      return "Inconsistent study-selection identity or provenance.lineage.";
    if (!Array.isArray(lineage.selection)) return "Invalid provenance.lineage.selection; expected an ordered list.";
  }
  if (!Array.isArray(cards) || !cards.length) return "Invalid cards; expected a nonempty ordered inventory.";
  const ids = new Set(), positions = new Set();
  for (const [index, card] of cards.entries()) {
    const prefix = "Invalid cards[" + index + "].";
    if (!record(card)) return "Invalid cards[" + index + "]; expected a card object.";
    for (const field of ["id", "name", "rank", "rank_label", "suit", "suit_symbol", "source_ref"])
      if (!nonempty(card[field])) return prefix + field + "; expected a nonempty string.";
    if (!["red", "black"].includes(card.color)) return prefix + "color; expected red or black.";
    if (!Number.isInteger(card.rank_order) || card.rank_order < 1 || card.rank_order > 13)
      return prefix + "rank_order; expected an integer from 1 to 13.";
    if (card.position !== index) return prefix + "position; expected the declared index.";
    if (!Number.isInteger(card.source_position) || card.source_position < 0 || positions.has(card.source_position))
      return prefix + "source_position; expected a distinct nonnegative integer.";
    if (ids.has(card.id)) return prefix + "id; duplicate card identity.";
    if (card.source_ref !== "cards:" + card.id) return prefix + "source_ref; does not match card identity.";
    if (identity.kind === "document-collection" && card.source_position !== index)
      return prefix + "source_position; does not match document order.";
    if (identity.kind === "study-selection" && lineage.selection[index] !== card.source_ref)
      return prefix + "source_ref; does not match ordered lineage selection.";
    ids.add(card.id); positions.add(card.source_position);
  }
  if (identity.kind === "study-selection" && lineage.selection.length !== cards.length)
    return "Invalid provenance.lineage.selection; length differs from cards.";
  return null;
}
const error = envelopeError(model);
const policy = error ? {error} : webPolicy(model.behaviors);
if (policy.error) {
  for (const id of ["draw", "discardButton", "shuffle", "reset"]) $(id).disabled = true;
  $("hint").textContent = "Cannot play this deck: " + policy.error;
  $("support").textContent = "No executable operations available.";
} else {
  start(model, policy);
}

function start(model, policy) {
  const declared = model.cards.map(card => ({ ...card }));
  let deck = declared.map(card => ({ ...card }));
  let drawn = null;
  let discard = [];
  const slot = $(policy.binding.slot);
  slot.dataset.owner = policy.binding.owner;
  slot.dataset.destination = policy.binding.destination;
  $("lesson").hidden = false;
  $("shuffleLesson").hidden = !policy.shuffle;
  $("support").textContent = (policy.shuffle ? "Declared: shuffle and draw without replacement. " : "Declared: draw without replacement. Shuffle is not declared and is disabled. ") + "The player-hand destination is bound only to this session's single display slot, not a player-owned hand. Discard and reset are demo controls.";
  const layouts = {
    2:[[50,72,0],[50,28,180]], 3:[[50,74,0],[50,50,0],[50,26,180]],
    4:[[30,72,0],[70,72,0],[30,28,180],[70,28,180]],
    5:[[30,72,0],[70,72,0],[50,50,0],[30,28,180],[70,28,180]],
    6:[[30,74,0],[70,74,0],[30,50,0],[70,50,0],[30,26,180],[70,26,180]],
    7:[[30,76,0],[70,76,0],[50,63,0],[30,50,0],[70,50,0],[30,24,180],[70,24,180]],
    8:[[30,76,0],[70,76,0],[50,63,0],[30,50,0],[70,50,0],[50,37,180],[30,24,180],[70,24,180]],
    9:[[30,78,0],[70,78,0],[30,60,0],[70,60,0],[50,50,0],[30,40,180],[70,40,180],[30,22,180],[70,22,180]],
    10:[[30,79,0],[70,79,0],[50,69,0],[30,59,0],[70,59,0],[30,41,180],[70,41,180],[50,31,180],[30,21,180],[70,21,180]],
  };
  function htmlText(value) {
    return value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
  }
  function center(card) {
    if (card.rank_order === 1) return `<strong class="ace">${htmlText(card.suit_symbol)}</strong>`;
    if (card.rank_order <= 10) {
      const pips = layouts[card.rank_order].map(([x,y,rotation]) => `<i style="left:${x}%;top:${100-y}%;transform:translate(-50%,-50%) rotate(${rotation}deg)">${htmlText(card.suit_symbol)}</i>`).join("");
      return `<span class="pips">${pips}</span>`;
    }
    return `<span class="court"><b>${htmlText(card.rank_label)}</b><i>${htmlText(card.suit_symbol)}</i></span>`;
  }
  function cardElement(card, small=false) {
    const element=document.createElement("article");element.className=`playing-card ${card.color} ${small?"small":""}`;
    element.innerHTML=`<span class="corner">${htmlText(card.rank_label)}<br>${htmlText(card.suit_symbol)}</span>${center(card)}<span class="corner bottom">${htmlText(card.rank_label)}<br>${htmlText(card.suit_symbol)}</span>`;element.title=card.name;return element;
  }
  const narrowTable = window.matchMedia("(max-width: 700px)");
  function render(message = "") {
    $("deckCount").textContent = `(${deck.length})`;
    $("discardCount").textContent = `(${discard.length})`;
    $("deck").innerHTML = deck.length ? '<div class="card-back">DODGE</div>' : '<p>Empty</p>';
    slot.replaceChildren(...(drawn ? [cardElement(drawn, narrowTable.matches)] : []));
    $("discard").replaceChildren(...(discard.length ? [cardElement(discard.at(-1), narrowTable.matches)] : []));
    $("draw").disabled = !deck.length || !!drawn;
    $("discardButton").disabled = !drawn;
    $("shuffle").disabled = !policy.shuffle || deck.length < 2;
    $("reset").disabled = false;
    const next = drawn
      ? `${drawn.name} is in the middle. Choose Discard drawn to clear it.`
      : deck.length ? "Choose Draw to turn over the next card." : "Deck empty. Choose Reset deck to start again.";
    $("hint").textContent = message + next;
  }
  function shuffle() {
    if (!policy.shuffle || deck.length < 2) { render("Shuffle unavailable. "); return; }
    for (let index = deck.length - 1; index > 0; index--) {
      const other = Math.floor(Math.random() * (index + 1));
      [deck[index], deck[other]] = [deck[other], deck[index]];
    }
    render(`Shuffled ${deck.length} cards. `);
  }
  $("shuffle").onclick = shuffle;
  $("draw").onclick = () => {
    if (!deck.length || drawn) { render("Draw unavailable. "); return; }
    drawn = deck.shift();
    render();
  };
  $("discardButton").onclick = () => {
    if (!drawn) { render("Nothing to discard. "); return; }
    discard.push(drawn);
    drawn = null;
    render();
  };
  $("reset").onclick = () => {
    deck = declared.map(card => ({ ...card }));
    drawn = null;
    discard = [];
    render("Original order restored. ");
  };
  narrowTable.addEventListener("change", () => render());
  $("identity").textContent = `DODGE ${model.dodge_version} · ${model.identity.kind}: ${model.identity.id} · definition ${model.identity.sha256.slice(0,12)} · source document ${model.provenance.document.id} · source ${model.provenance.document.sha256.slice(0,12)} · catalog ${model.provenance.catalog.sha256.slice(0,12)}`;for(const card of declared)$("inventory").append(cardElement(card,true));render();
}
