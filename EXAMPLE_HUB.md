# DODGE Example Games Hub

## Try the deck in one minute

[Open Standard 52](https://jmbjr.github.io/DODGE/examples/standard-52-card-deck/) in a browser. Start with a fresh deck and leave Shuffle alone for now.

| What you do | What you should see |
| --- | --- |
| Draw | The ace of clubs appears in the middle. 51 cards remain. |
| Discard drawn | The ace moves to the discard pile. Draw becomes available again. |
| Draw | The two of clubs appears beside the ace. 50 cards remain in the deck. |

**Does the ace win?** Give one player the ace and the other the two. If you choose aces high, the first player wins. Change to aces low and the other player wins. The same two cards support both rules. You judge this comparison yourself.

Try Shuffle now. It mixes the remaining 50 cards. The two stays in the middle and the ace stays on the discard pile. The grid of 52 cards is a reference list, so it stays in the same order. Discard and draw to see another card. Reset returns all 52 to their original order.

## What DODGE contributes

Follow the ace of clubs from the design to the table.

1. The [card catalog](draft/v0.2.1/examples/standard-52-card-deck/data/standard-52-card-catalog.json) gives the card its identity, rank and suit.
2. The [DODGE document](draft/v0.2.1/examples/standard-52-card-deck/standard-52-card-deck.dodge.json) assembles the deck and places it on the table.
3. The [resolver](draft/v0.2.1/examples/standard-52-card-deck/resolve.py) checks that all 52 cards are present exactly once and passes the assembled list to the browser and the printable PDF. Find the same ace on the first printed sheet using the PnP link on the [hub](https://jmbjr.github.io/DODGE/).

The browser moves cards. In this example, the declared player-hand destination binds to a single demo-session display slot, not to an actual player's hand. Discard and reset are demonstration controls, not DODGE-declared game rules. At a physical table you move cards yourself. The Tabletop Simulator file currently lists card identities and build information only.

## Design exercise — a custom War deck

The demo stops at handling cards. To design a game, agree on one round first.

- **Deck.** Keep the standard 52 as a control. For a first custom test, try just the four aces and four twos. Give the variant its own selection and checks so the reference deck still has 52 cards.
- **Deal.** How many players are there? How do they split the cards and reveal a pair?
- **Compare.** Decide the winning rank in the game rules. The ace appears first in the catalog, which says nothing about its strength.
- **Tie.** Try two aces. What should happen if a player lacks enough cards for your tie rule?
- **Continue.** Who takes the cards, in what order, and when does play end?

Write down the starting piles, the two revealed cards and the expected piles after one turn. Run the same pair with the other ranking. That gives a future implementation two concrete tests. The current example does not automate War.

## Release model

- Canonical sources and a DODGE document resolve once into a neutral model.
- Web, Print-and-Play, and Tabletop Simulator targets consume that same resolved identity and ordered inventory.
- The normal game route opens the latest build.
- Released Web builds and downloads are immutable and source-SHA addressed.
- `versions.json` preserves the build catalog.
- `build.json` records exact source identity, resolved-model identity, target hashes, executable semantics, and unsupported semantics.
- Generated artifacts live under `examples/`; they are outputs, not game-authoring sources.

The first vertical slice is the Standard 52-card deck. It provides a bounded Standard 52 Web deck demonstration, a duplex-aligned poker-size PnP PDF, and an explicit TTS metadata placeholder that preserves source identity and ordered card IDs without claiming a playable package.

## Local build

```sh
pip install -r draft/v0.2.1/examples/standard-52-card-deck/requirements.txt reportlab
python draft/v0.2.1/examples/standard-52-card-deck/validate.py
python tools/build_example_hub.py --source-sha "$(git rev-parse HEAD)"
```

Serve the repository root over HTTP to exercise the Hub and Web example. Opening files directly with `file://` will prevent browser `fetch()` calls.

## Automation

`.github/workflows/example-hub.yml` validates the DODGE source and contracts, builds all targets, checks ordered identity parity, and performs a canonical-data perturbation test. On a push to `master`, it commits a new immutable generated release. Changes containing only generated `examples/**` files do not retrigger the workflow.

## Phase 2A — declared behavior and acceptance evidence

**Voice** · Engineering AI | **Human sponsor / acceptance owner** · Integration Lead (jmbjr) | **Kind** · Directed implementation draft, 20 December 2026; example-local policy choices are Engineering proposals, not accepted shared architecture | **Scope** · jmbjr/TheFountain#218 under jmbjr/TheFountain#213. Direct Integration Lead instruction authorized this dedicated DODGE branch, code, tests, docs and draft PR to master; no merge, deployment, workflow/spec changes, TheFountain writes or Phase 2B changes.

### Operation boundary

The unchanged resolver returns the ordered cards and behavior declarations. The Hub builder classifies supported behavior by type before writing any artifact. The Web module separately checks its fetched resolved model before wiring play handlers. The two checks intentionally protect different boundaries; the fixture tests compare their results. This is a narrow reference-example capability profile, not a generic DODGE validator or versioned Web export contract.

| Resolved declaration | Example behavior |
| --- | --- |
| One draw, explicitly replacement false, destination player-hand | Move the next occurrence out of the remaining ordered deck into the session's single drawn slot. Only draw when the deck is nonempty and the slot is empty. |
| One shuffle, no additional options | Shuffle only the remaining deck, when at least two cards remain. Preserve the slot, discard and static reference inventory. |
| Shuffle omitted | Do not infer or implement shuffle. Disable the control, hide its lesson and omit it from executable capability metadata. Reset still works. This is an example-local omission policy proposed for review. |
| Replacement true or absent; absent or alternate destination; missing/duplicate draw; duplicate shuffle; unsupported type or options | Builder fails explicitly before artifact creation. If a resolved input reaches the browser directly, all four controls remain disabled, no play handlers are installed and the status explains why. Do not invent reinsertion, default draw behavior or actor bindings. |
| Discard drawn / Reset deck | Demo controls only. Discard moves the displayed card to discard; reset creates fresh deck state in declared order, clearing display and discard. No source behavior or game turn is implied. |

The binding is destination player-hand → owner demo-session → slot drawn. The owner is the isolated demo session, not a modeled actor; it has one card at a time. There is no player identity, multiple-hand routing, privacy or hand capacity contract. An alternate destination is rejected rather than silently mapped to this slot. The actual rendering uses the accepted slot binding. Two separately initialized sessions use separate deck/display/discard state. No claim of genuine player-hand ownership; 2C must select that boundary before reusable hands are claimed.

The existing build.json executable_semantics list is derived from the accepted declaration plus explicit demo controls. The example metadata additionally separates declared_operations and demo_controls and records destination_binding. These are example-build annotations, not DODGE schema fields or a proposed shared Web format. Existing target status and identity remain. A rejected build writes no Web, PnP, TTS or latest/version artifacts in a fresh workspace: conservative whole-Hub rejection, not a claim that static print cannot represent the cards. Unsupported browser inputs have no executable capabilities. The generated HTML's guided lesson is hidden until successful classification; shuffle instructions appear only if declared. The dead, unused app_js() builder string was removed rather than maintaining two handlers.

Rejected alternatives: silently assume replacement false or default shuffle; invent reinsertion policy, new player/hand objects or target-owned game semantics; weaken the Standard 52 validator; implement a general adapter or share files with Phase 2B. Reopen only with Integration review and evidence in #220. PnP and TTS generation algorithms are unchanged.

### Reproducible regression

From a clean checkout at the draft head, with Python, Node and the existing example dependencies installed:

```sh
pip install -r draft/v0.2.1/examples/standard-52-card-deck/requirements.txt reportlab
python tools/test_standard_52_behavior.py
# Historical negative control (expected nonzero exit):
git show eb10c28d692ea90303be530e59ba63c959c6538a:hub-src/standard-52-app.js > /tmp/standard52-legacy.js
python tools/test_standard_52_behavior.py --runtime-override /tmp/standard52-legacy.js
```

The driver copies the example and schemas into independent temporary workspaces, perturbs only disposable DODGE documents by behavior type, runs the existing validator unless explicitly skipped, resolves each, and runs the real Hub builder. Supported builds have byte-identical Web JS; rejected inputs use the identical generated baseline JS with their own resolved payload. Build IDs are synthetic, not releases. The Node harness executes the real module in isolated mock DOM sessions, not a copy of its state transition logic; deterministic random = 0 for reorder. It directly invokes disabled handlers to verify guards. Source/catalog bytes and all 52 ordered card facts remain unchanged. No workflow edit; the new command is an explicit review test, not automatically run by existing CI.

**Observed, exact executable/input revision:** 9af29aa63451a35e0b6c84a5101ca4c41a164f42. Python 3.13.5, Node v22.16.0, ReportLab 4.4.9. Direct git clone/ls-remote was blocked by DNS; a reconstructed local source subset was verified by Git blob identities (below). Ran `python tools/test_standard_52_behavior.py --skip-schema`: nine builder cases passed (two built, seven rejected before writing any artifact), nine handler groups passed. Ran the same suite with `--runtime-override legacy-app.js` (historical blob a5652c2d5a385693af1a9765675c4ef1dee99913): all nine runtime groups failed as expected, including shuffle enabled when absent and missing replacement/destination diagnostics. This negative control uses the candidate builder plus historical runtime, not a historical builder replay. The earlier accepted Phase 1 audit already documented legacy replacement depletion and shuffle reorder.

| Input / action | Expected and observed (builder + Node mock DOM) |
| --- | --- |
| Baseline: draw → discard → draw | 52→51→50; A clubs in discard, 2 clubs in bound display, count 1 discard. Both declared operations advertised; demo controls separate. PASS. |
| Baseline shuffle, RNG 0 | Keep count 50 and both displayed cards unchanged; discard 2 and draw 4 clubs. PASS. |
| Shuffle omitted | Build has draw only (plus demo controls); shuffle disabled, lesson hidden, direct handler invocation cannot reorder; third draw is 3 clubs, not 4. Reset leaves shuffle disabled. PASS. |
| replacement true | Resolver passes changed declaration; builder rejects before writing, same runtime shows replacement unsupported with no active handlers or state change. PASS. |
| destination other-player-hand | Resolver passes alternate destination; builder and unchanged app reject, no slot ownership or mutation. PASS. |
| Missing draw, duplicate draw, return, draw parameters, missing replacement (five separate variants) | Builder rejects each before output; same app displays corresponding unsupported/missing diagnostic, no play. PASS (5). |
| Occupied/empty slot, exhaustion, shuffle under 2 | Rejected handler calls preserve snapshot; all 52 drawn exactly once in original order after reset; deck empty, discard 52; extra draw/discard rejected. Reset restores 52, A clubs first. PASS. |
| Two independent demo sessions | A draw changes A only; B starts 52, B draw/discard leaves A's displayed ace intact; A reset leaves B at 51/discard 1; original model unchanged. PASS. |

Verified blobs in the tested subset: source catalog 428d7f4a5ce64754dd2a6aaafc97a24d95fb503e (SHA-256 eca0b58f3346627b5bab268841316162c053c3c44d71d33cbcf12537cfc1ee6b), document 9011509ac83f1569d30e0a66d0da0aac1a1181aa, resolver 6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be; candidate app 23ccfa4061751ab12c2c7b80b60c058b924ff3c0, builder 6e1306a5b91f9eb42cfaff78fb9f50128edb9f78, harness 8fef29e8941f1aecf3f3c4a19447f1d8aace8931, driver d62bcc7fce742e80cbf05433f64ca4d6854265e0. The local source subset did not contain the complete schema/contract set; full validation is therefore not claimed. The full-checkout command defaults to running it. Chromium 144 launched, but navigation to a local HTTP server failed with ERR_BLOCKED_BY_ADMINISTRATOR before page load; no real-browser, narrow-viewport or physical phone pass. Do not bypass that policy. Existing CI runs validation/build/identity/catalog perturbation but not this new suite, and does not establish runtime conformance. No G-level or complete DODGE conformance claimed.

### Phase 2C handoff / persistent checkpoint

Live reconciliation on 20 December: TheFountain main 30bc477e24fceb869ea321c8b5bdbe48c8a5868e; DODGE master eb10c28d692ea90303be530e59ba63c959c6538a. Phase 1 guide #216 and audit #217 merged at 10ea331 and c2dfb55 respectively; DODGE #47 merged at 2094fd8, distinct from generated release commit and TheFountain's v0.2.1 conformance pin 978700d. Five supplied portable files match accepted edition 8 by Git blob SHA; WORK.md absent from uploads, live WORK read. Accepted CURRENT_STATE is stale relative to #212/#216/#217 and this track; shared index/current-state changes require separately scoped TheFountain work. #213/#218/#219/#220 open, no replies at check; #220 held. TheFountain drafts #206/#210 and E1/#205 are independent. DODGE #48 appeared during this work: independent Phase 2B draft head 7264232a2fcdbf6e835d4093680245f17cf04ee4, no submitted reviews/threads at check. Its four files are entirely under the eight-card-study sibling; no path overlap with 2A. Its reported neutral result/sidecar and pile exercise are not an accepted shared API or production hand implementation.

Public CI safety: existing example-hub.yml runs on PRs touching hub-src or builder; its generated-release commit is guarded by push on master. No workflow, spec, canonical sources, validator/resolver, generated examples, Phase 2B files, upstream issues or TheFountain files changed. Human merge can trigger release; no dispatch or deployment authorized. Pending branch/PR is not main acceptance.

**Smallest tested input:** ordered resolved cards (existing identity and provenance), one explicit draw declaration, optional shuffle by type. **Output/observable effect:** isolated remaining order, one demo-session display slot and discard, control availability, diagnostic and source/build identity. The implementation currently uses DOM handler state; do not standardize this shape or add a second rules source. For 2C compare #48's ordered IDs, source positions, lineage and inherited neutral behavior with this input; do not run the derivative through the strict 52-card builder. Select a versioned Web export and shared operation/state adapter with explicit destination binding and owner, diagnostics for unsupported modes, and separate demo controls. Preserve card facts, per-instance isolation and provenance; keep UI presentation separate. Re-run both exact-revision suites, verify full schema/contract validation and actual browser desktop/narrow viewport on both decks, draw 52→51 and 8→7 using one adapter, then only after acceptance consider War. Relate unsupported-declaration and omission perturbations to DODGE#31 conformance; derivative lineage to DODGE#5. No issue maintenance in this scope.

**Disposition:** accepted main contains the original sources and historical audit, not these policies. The directed 2A proposal, test evidence and handoff are recorded on this branch pending Integration Lead review. No new shared approval is inferred. No conversation-only design decision is needed to reproduce these tests. The local subset and synthetic builds are disposable, not published evidence. Browser and full-schema validation gaps are explicitly open. **One next action / owner / prerequisite / blocker and smallest unblock:** Integration Lead commissions the #220 joint review of the two draft heads and selects compatible input/output and repo owners; run the full 2A command in a complete checkout and replay 2B's suite before accepting claims. Phase 2A and 2B are independent; both handoffs plus human selection are hard prerequisites to 2C implementation, not to review. If browser policy blocks the reviewer, use a permitted local browser environment; do not bypass controls or deploy as a substitute. No merge or Phase 2C authorization requested by this handoff.


### Review correction · optional behaviors property omitted (20 December 2026)

**Voice** · Engineering AI | **Human sponsor / acceptance owner** · Integration Lead (jmbjr) | **Kind** · Direct scoped review correction, user relay in conversation (not a GitHub review submission) | **Scope** · DODGE PR #49 / jmbjr/TheFountain#218, no Phase 2C implementation.

The Integration Lead identified that deleting the entire optional collection `behaviors` property passes DODGE core schema validation but the pinned Standard 52 resolver raises `KeyError: 'behaviors'` at its final model construction. This differs from omitting only shuffle or draw from a present list. A valid deck definition is not necessarily supported for Web play. The example requires an explicit draw; do not infer default behaviors.

**Decision:** retain the exact resolver blob `6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be` pinned by PR #48's study.py. The Hub builder translates only the pinned resolver's `KeyError("behaviors")` into a Web-specific SystemExit before any generated output. Other KeyErrors propagate. The Web module independently diagnoses an absent property if given a synthetic negative payload, with no handlers or mutable play state initialized. No source document, catalog, resolver, validator, schema, workflow, derivative or generated artifact changes. Rejected alternatives: change the shared resolver now (would invalidate #48's exact blob check); add default operations or silently resolve an empty list (changes semantics); catch all KeyErrors (masks unrelated data failures). This is a local compatibility shim, not a general resolver correction; revisit with both PR owners and a deliberate pin migration when separately authorized. The raw resolver and the example validator that calls it still fail on this schema-valid input; do not claim they were fixed.

**New fixture:** `missing-behaviors`, separate disposable copy. The driver validates the whole DODGE document directly against the exact core schema rather than calling validate.py's main, because main also invokes the failing resolver. It proves the pinned resolver fails before output, then runs the real builder and checks exit 1, exact diagnostic, no traceback/KeyError and no generated artifacts. For independent browser defense it removes behaviors from a baseline-resolved copy and labels this as a synthetic negative input, NOT resolver output. All previous tests remain; negative runtime cases also assert no installed handlers.

Expected and observed:
- Core schema: PASS for omitted property, as in human review.
- Direct resolver: exit 1, `KeyError: 'behaviors'`; no resolved file.
- Hub builder: exit 1, `Cannot build Standard 52 Web example: No deck behaviors declared; the Web example requires a declared draw.` No traceback or output directory. An independently exercised missing-members KeyError still propagates.
- Unchanged generated app with synthetic negative input: `Cannot play this deck: No deck behaviors declared; the Web example requires a declared draw.` All four controls disabled, no handlers, no slot owner or mutation.
- Existing baseline, no-shuffle and seven other rejection cases: all PASS, including actual state transitions, exhaustion/reset and isolation.

**Executed evidence:** code/test revision `23c273913f87fb9fa3c9dc87f78059a34294f8fd`. Python 3.13.5, Node v22.16.0, ReportLab 4.4.9, jsonschema 4.26.0. Direct Git clone still DNS-blocked. Reconstructed required source subset with verified exact Git blob identities: builder `02ff0400a520e88e3168c5ee20a0920244ab1371`, Web JS `e47dfdbf2f31ce4f71b79f2434aae8a1f0c15f8a`, driver `b637b77cc3232816fdb751d6673b66e1c62fc5e9`, harness `2b4171da0be0347d26ec5be23adeeda10119d196`, resolver/document/catalog unchanged as above. Verified core schema `d52558dc4cf11feb3a11d0c0d645b36a9d04a3b5`, export schema `eb7832d256746db708b00708628b4bf249a3edcb`, validator `5e4f5af06c133f7030d76023eff053a985fc1052`, PnP contract `d338d64d5be95b44f575224cd084538bc7d951e1`, TTS contract `1cf048c3073bf9a4bdcfdfe1d839e4031a6ad74b`.

Ran `python tools/test_standard_52_behavior.py --skip-schema` with the actual builder and Node harness: 10/10 builder cases (two builds, eight rejected) and 10/10 mock-DOM groups PASS. Full subprocess command with schema enabled was attempted but timed out locally after the first four complete cases; subsequently exercised all ten exact core-schema checks in one Python process using the unchanged validate.validate_file and the actual driver's change_document. For nine existing fixtures, both export-contract checks and the strict resolver/inventory checks also passed; for missing-behaviors, core schema alone passed as intended. The targeted direct resolver/Hub CLI and unrelated KeyError checks were separately executed. Thus both halves of the intended regression have observed evidence, but do not claim an uninterrupted full-command run. No fresh real-browser/viewport evidence; existing CI does not run the new regression command automatically. Replay in a full checkout with `python tools/test_standard_52_behavior.py`.

**Live reconciliation:** TheFountain main `30bc477e24fceb869ea321c8b5bdbe48c8a5868e` and DODGE master `eb10c28d692ea90303be530e59ba63c959c6538a` unchanged at start. #213/#218/#219/#220 open, no issue replies; #49 prior draft `ac33d58602bca482d3e8ae3b85af8be043dad21e`, no submitted review or inline thread; the correction is direct human direction, not inferred from a prefix. #48 draft remains `7264232a2fcdbf6e835d4093680245f17cf04ee4`; explicit resolver blob pin verified in study.py and matches master and both draft heads. TheFountain #206/#210 and E1 remain independent. Five portable uploads match accepted edition 8; WORK live read, CURRENT_STATE stale as noted above. No source or policy accepted by this draft. The original PR's evidence remains historical; this subsection supersedes its case counts and test revision. No shared dependency changes or cross-PR file overlap. Next owner: Integration Lead review the updated #49 head and #48 exact head together, verify the new regression and choose ownership of a future general resolver change if needed. The current shim does not block review of #48; both handoffs and explicit human scope selection remain hard prerequisites for #220 implementation. No merge, deployment, issue changes or Phase 2C work.

## Phase 2C — shared deck adapter (draft)

**Authority:** Integration Lead direct scoped instruction, 21 Dec 2026; Engineering AI proposes an example-local interface and parent-drift policy. References jmbjr/TheFountain#213 and jmbjr/TheFountain#220 without closure. DODGE base b474e265e0a7f3c53269ba727b9fd246f8062fb4 follows merges #48 (a5b7ff7) and #49 (94da673); post-merge workflow runs 50925250848 and 50925706241 passed. TheFountain main 30bc477e24fceb869ea321c8b5bdbe48c8a5868e; #213/#218/#219/#220 open, no replies; #206/#210 independent drafts. Five supplied project files match accepted main, WORK read live; CURRENT_STATE historical. The human independently reviewed prior 10 builder cases, 10 runtime groups and five study tests. No TheFountain writes; reconciliation separately authorized.

**Boundary:** Strict Standard 52 validator/resolver and Phase 2B selection/validator stay unchanged. The common example-local `dodge-example-web-deck.v1` web.json carries identity (document-collection vs study-selection; exact source or selection digest), provenance (document, catalog, full derivative lineage including pin), ordered canonical card IDs, local and source positions/references, component/back and declared behaviors. The study does not become a DODGE document. Both builds use identical app.js bytes, with private per-page pile/drawn/discard state; no size-based runtime branches. Same policy: optional declared shuffle, non-replacement draw, abstract player-hand bound only to demo-session/drawn. Demo discard/reset are not declared game rules. Unsupported required behavior fails before play. No War, multiplayer, hand model, target-manifest or full conformance claim. Original resolved.json, Standard PDF/TTS metadata, guided draw-discard-draw and historical releases preserved; derivative Web only. Build records Web payload SHA separately.

**CI:** Existing workflow intentionally changes parent catalog/document, then restores them on master publication. When parent bytes differ, Standard 52 can build independently but study is explicitly unavailable in catalog, no new derivative artifact/link; no repinning. Other selection/resolver failures on accepted parent stop before output. Resolver blob stays 6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be. Changing it requires coordinated migration. No CI, deployment, merge or spec change.

**Teaching:** Accepted Phase 2B recipe A♣, 2♣, Q♣, K♣, A♥, 2♥, Q♥, K♥ in order. Alternate paper/reveal examples and first-eight truncation negatives are not the working deck. Start with a deck and facilitator guide reachable from normal Hub; working interactions separate from paper predictions. Ace-high/low executable comparison, human unaided trial and physical-device/print verification deferred.

**Replay:** Full checkout, Python 3.12+, reportlab, jsonschema and Node:

    python draft/v0.2.1/examples/standard-52-card-deck/validate.py
    (cd draft/v0.2.1/examples/eight-card-study && python -B -m unittest -v)
    python tools/test_standard_52_behavior.py

Ten existing builder fixtures and ten runtime groups retained, cross-deck projection/provenance, both catalog links, identical app bytes, draw, destination, isolation, reset, exhaustion and fixed-RNG shuffle added. Synthetic derivative omission, replacement and unknown-version payloads test runtime defense only; do not repin the study. For real-browser evidence separately install Playwright and Chromium (python -m playwright install chromium), run:

    python tools/test_shared_web_browser.py

This optional script builds a disposable Hub and exercises normal entry, both decks, reset and guide at 1280x800 and 390x844. No CI changes. Do not claim a real browser pass from simulated DOM. Manual path: root Hub → either Open Web → Draw → check 52→51 or 8→7 and A♣ → Reset deck; compare tabs. Historical deployed site remains old until human merge and release.

**Observed preflight:** candidate JS body at code commit 90a7b58d3c971949b8190d83fb886fc155049863 executed in connector JavaScript mock DOM using published Standard resolved cards and synthetic derivative projection of accepted selection; both counts, displayed ace, isolated reset, omission and replacement rejection passed. Not a full builder/Node/real-browser run. Git checkout blocked by DNS; exact-head regression and browser checks remain pending unless subsequent evidence recorded. Existing workflow does not run new suite automatically.

**Debt/next:** Standalone resolver/validator still KeyError on optional absent behaviors; preserve #48 pin and #49 Web diagnostic. Proposed migration only with explicit coordinated authorization: resolve absence without inventing behavior, keep Web draw requirement, update pins and test both strict validators. No shared architecture approval. Integration Lead reviews exact draft, checks and reruns missing regression/browser evidence before acceptance; Phase 3 separately authorize comparison policy using same fixed reveal with only declared rule changed, reject missing policy/ties/insufficient cards. #213 remains open. TheFountain docs/consumer work separately directed.

### Integration review correction · 21 December 2026

**Authority and scope:** direct scoped Integration Lead instruction to address [review comment 7930999026](https://github.com/jmbjr/DODGE/pull/50#issuecomment-7930999026), reviewing `9325f0f239969c2b6b524bb5574aefcff94f4da4`. Reviewed baseline independent evidence: all 10 builder cases, 12 Node groups, five study tests and full schema-enabled replay passed. Browser launch failed for that reviewer (missing Chromium). This correction is on the same draft branch; DODGE master `b474e265e0a7f3c53269ba727b9fd246f8062fb4`, TheFountain main `30bc477e24fceb869ea321c8b5bdbe48c8a5868e`, #213/#218/#219/#220 open, no new replies; unrelated #206/#210 drafts remain independent. Five portable files match accepted live hashes; WORK and CURRENT_STATE checked live, the latter historical. No writes to TheFountain.

**Observed failures and decisions:** before correction, the reviewed runtime accepted numeric identity.sha256 and threw `model.identity.sha256.slice is not a function` with all four handlers installed; deleting cards[0].name allowed Draw and displayed “undefined is in the middle.” Both reproduced using its exact JS in a connector mock DOM. Revised example-local envelope validation checks version, typed nonempty IDs and display fields, 64-character lowercase hex SHA-256s, 12–40-character hexadecimal build revision, identity kind, document/catalog provenance, study-lineage consistency, ordered distinct member identities/positions, rank order, and supported display colors. Failure is field-specific, before start(): controls disabled, no handlers, no inventory/counts/identity or owner binding. Text inserted into card HTML is escaped; this is an additional narrow defensive presentation decision, not a change to card facts. The source validators remain authoritative for real hash/pin verification and canonical membership. The Web check verifies shape and internal consistency, not cryptographic authenticity, general DODGE validity or real hand ownership. Rejected alternatives: trust truthiness, add display defaults, change the source schema, re-pin the resolver or duplicate the adapter.

**Exact executable revision:** `ce4762accc504b5aef054bd5920b49c38f04d536` (review correction code commit). Subsequent documentation-only commit records the following results. Tested repository blob identities:
- `hub-src/standard-52-app.js` 45f3cf98f38cd216bbd1b9cbc336e5ddbd3d1a9b
- `hub-src/test_standard_52_app.mjs` 7ace60b54e43dfe06816a563bb09c49ec4fe5859
- `tools/build_example_hub.py` 5900c428fbb6ca810b4b51bd0b7e71baf2a40f85
- `tools/test_standard_52_behavior.py` 1aa84e4967339bc361ea5cc0be08eb4f84779182
- `tools/test_shared_web_browser.py` 195ef1a5c210dcf73e99ddb6253a24d784dfd0e5
- Original resolver 6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be, generator 2ef2125fe0d4f137286b38cfc0a1a59ef7198846, document 9011509ac83f1569d30e0a66d0da0aac1a1181aa, catalog 428d7f4a5ce64754dd2a6aaafc97a24d95fb503e; study selection a95e210030624841818cadbccfdb9356473003f7, study.py 7805a630fd1a76db86b6a374a0ef171142b36f97, test_study.py 0bc3855448959c62d27cb0e6d61d8c1524cd8021. No source changes or pin migration.

**Observed verification:** Direct Git checkout failed DNS (github.com). Reconstructed a disposable relevant source subset from the exact GitHub file contents, regenerated the parent document/catalog, verified every copied executable/input and root Hub/guide/CSS blob against the reviewed code revision. Python 3.13.5, Node v22.16.0, ReportLab 4.4.9. The actual commands ran:
- `(cd draft/v0.2.1/examples/eight-card-study && python -B -m unittest -v)`: 5/5 passed, including pin/source mismatch and independent piles.
- `python tools/test_standard_52_behavior.py --skip-schema`: 10/10 builder cases (2 successful, 8 rejected before output), 60/60 Node mock-DOM groups (12 prior + 44 field mutations on both decks + 3 lineage negatives + 1 display escaping). Uses actual builder-generated baseline/derivative and disposable negative variants; both app bytes identical. Both draw counts, correct ace, isolated reset, exhaustion, fixed-RNG shuffle and declaration omission, unsupported behavior and absent-behaviors diagnostic pass. No schema variant replay locally: the source subset omitted schema files. The prior independent reviewer ran the full schema-enabled suite on 9325f0f; those validation inputs, builder and Python driver are unchanged. Fresh [PR workflow 50931348180](https://github.com/jmbjr/DODGE/actions/runs/50931348180) for ce4762a passed Standard 52 schema/export checks, validation lifecycle, actual builder, parity and catalog perturbation; publication skipped. This workflow does not run Node/new browser tests.
- Negative control: same command with `--runtime-override` pointing to old reviewed app blob 4738ef9805b388963e0d54d089d10c89b50b6842: exit 1, all prior 12 groups pass, all 48 new groups fail, including numeric hash TypeError and missing-name acceptance on both decks. This distinguishes the correction from the original.
- Exact code-revision local build (`python tools/build_example_hub.py --source-sha ce4762accc504b5aef054bd5920b49c38f04d536`): both catalog entries and generated paths available; shared app SHA-256 8972e24841e32e23e8bff773a7551badf9c999e8db58b43c199f8d51018013e6. Standard web.json SHA-256 8804f17fa9144ce2bbeeacd336bb5d856c4ce2e13eb30e380eb5a096c7f67485; derivative ee4fad1d24c67cf7544a4c95c6f89ab1b0031662ab0b4ff9f5164ff4ab8b5b5b. These hashes are for the named code revision, not arbitrary later build IDs.
- Real browser: `python tools/test_shared_web_browser.py --chromium-executable /usr/bin/chromium` built both fixtures, checked identical generated app bytes, launched Chromium 144.0.7559.96, then failed on first `page.goto` to local Hub with `net::ERR_BLOCKED_BY_ADMINISTRATOR` (exit 1). Separate navigation attempts to the actual locally generated candidate Hub at 1280×800 and 390×844 failed with the same error. Neither viewport, interactions, visual layout nor guide navigation is verified in a real browser. Do not circumvent the environment restriction. The extended script exercises both decks from normal Hub at both viewports, independent reset and guides; intercepts only the disposable web.json response for omitted shuffle, replacement=true, numeric hash and missing name on both decks; checks ordered third card, disabled shuffle after reset and no handlers/initialized state on rejected inputs. Actual browser assertions remain pending. No physical device test requested.

**Manual acceptance before merge:** Clone the PR branch into a disposable checkout and compare HEAD to the exact current PR head; the published Pages site is NOT this candidate. Run from repository root:

    git clone --branch engineering/i220-shared-web-adapter https://github.com/jmbjr/DODGE.git dodge-review
    cd dodge-review
    git rev-parse HEAD
    python -m pip install -r draft/v0.2.1/examples/standard-52-card-deck/requirements.txt reportlab
    python tools/build_example_hub.py --source-sha "$(git rev-parse HEAD)"
    python -m http.server 8000 --bind 127.0.0.1

Open http://127.0.0.1:8000/ in desktop browser; repeat at 390×844 responsive viewport. Choose both Open Web entries in separate tabs. Standard Draw → 51 and A♣; Discard drawn → Draw gives 50 and 2♣. Study Draw → 7 and A♣; reset study to eight while Standard remains unchanged; reset Standard to 52. Check controls, readable table/cards and Start with a deck → Facilitator guide, paper exercises distinguished. For negative/changed inputs use the browser script (install Playwright/Chromium; or --chromium-executable with installed binary), or save a copy of each freshly generated web.json from its build directory, edit ONLY a disposable copy, refresh from the Hub and restore before each case. Remove shuffle entry: disabled shuffle/hidden instructions, third draw 3♣ (Standard) or Q♣ (study), reset keeps shuffle disabled. Set draw.replacement=true: explanatory diagnostic, all four controls disabled, no cards/counts/owner; repeat with identity.sha256=42 and delete cards[0].name, expect corresponding field diagnostic and no initialized state. In DevTools console confirm `["draw","discardButton","shuffle","reset"].every(id => document.getElementById(id).disabled && document.getElementById(id).onclick === null)` is true for rejected variants. Restore original generated payloads; don't commit generated files or use altered payloads as releases. Record exact head, browser/version, both viewport observations and any failure.

**Handoff:** Integration Lead reviews the exact new draft head and performs browser acceptance; full schema-enabled variant rerun is available in full checkout and prior reviewer evidence plus fresh CI covers unchanged validation sources. Real browser verification is the outstanding #220 hard gate; no deployment, merge, spec/CI changes, TheFountain writes or Phase 3 implementation. The pinned resolver's absent-behaviors KeyError remains explicitly deferred; separate authorization required for migration, cross-repository documentation and consumer work. Keep #213 open. No new shared policy approved.

### Browser acceptance for pull requests

The Integration Lead authorized browser CI for Phase 2C after the local browser check was blocked. This supersedes the earlier CI restriction for this check only. The [Deck browser acceptance workflow](.github/workflows/deck-browser.yml) runs on pull requests that change the deck examples, Hub, browser test or workflow. It checks out the PR head with read-only repository access and builds in a temporary directory. Release generation and publication stay separate.

From a phone, open the **Deck browser acceptance** run for the reviewed commit. Check for both Chromium results (390 × 844 and 1280 × 800). Open the screenshot PDF in the summary while signed in to GitHub. It is retained for 14 days. Each size shows the catalog, both first draws, the second Standard draw and both guides. The narrow viewport checks the layout in desktop Chromium. Physical-device testing remains separate.

The test also checks isolated reset, omitted shuffle and rejection of replacement, numeric digests and missing card names. A failed run requires investigation before acceptance. To reproduce the report locally after installing the browser dependencies, run `python tools/test_shared_web_browser.py --source-sha "$(git rev-parse HEAD)" --report /tmp/deck-review.pdf`. No generated build or screenshot belongs in the repository.
