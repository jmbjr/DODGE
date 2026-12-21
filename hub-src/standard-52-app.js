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
function envelopeError(value) {
  if (!value || value.format !== "dodge-example-web-deck.v1")
    return "Unsupported Web deck format.";
  if (value.dodge_version !== "0.2.1" || !value.identity?.id || !value.identity?.sha256 ||
      !value.provenance?.document?.id || !value.provenance?.document?.sha256 ||
      !value.provenance?.catalog?.sha256)
    return "Missing Web deck identity or provenance.";
  if (!Array.isArray(value.cards) || !value.cards.length ||
      value.cards.some((card, index) => !card || typeof card.id !== "string" ||
        card.position !== index || typeof card.source_ref !== "string" ||
        !Number.isInteger(card.source_position) || card.source_position < 0 ||
        !Number.isInteger(card.rank_order) || card.rank_order < 1 || card.rank_order > 13) ||
      new Set(value.cards.map(card => card.id)).size !== value.cards.length)
    return "Invalid ordered Web card inventory.";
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
  function center(card) {
    if (card.rank_order === 1) return `<strong class="ace">${card.suit_symbol}</strong>`;
    if (card.rank_order <= 10) {
      const pips = layouts[card.rank_order].map(([x,y,rotation]) => `<i style="left:${x}%;top:${100-y}%;transform:translate(-50%,-50%) rotate(${rotation}deg)">${card.suit_symbol}</i>`).join("");
      return `<span class="pips">${pips}</span>`;
    }
    return `<span class="court"><b>${card.rank_label}</b><i>${card.suit_symbol}</i></span>`;
  }
  function cardElement(card, small=false) {
    const element=document.createElement("article");element.className=`playing-card ${card.color} ${small?"small":""}`;
    element.innerHTML=`<span class="corner">${card.rank_label}<br>${card.suit_symbol}</span>${center(card)}<span class="corner bottom">${card.rank_label}<br>${card.suit_symbol}</span>`;element.title=card.name;return element;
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
