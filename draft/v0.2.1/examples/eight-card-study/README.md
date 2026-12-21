# Eight-card study — Phase 2B

Engineering AI draft, 20 December 2026. Human decision owner: Integration Lead (jmbjr). Direct scoped instruction selects Phase 2B, branch engineering/i219-eight-card-study, and draft PR to master; no merge, deployment, spec/workflow changes or TheFountain writes. Track [TheFountain #219](https://github.com/jmbjr/TheFountain/issues/219) and [#213](https://github.com/jmbjr/TheFountain/issues/213) without auto-closing. Phase 2A (#218) is independent.

## Recipe, not a mutable pile

The accepted teaching guide selects A♣, 2♣, Q♣, K♣, A♥, 2♥, Q♥, K♥ so two suits and the ace/king comparison can be discussed later. The study is not War and defines no rank strength. Selection.json (lowercase filename: selection.json) is an example-local, strictly validated lineage sidecar: its sole semantic change is selecting eight ordered references from the immutable Standard 52 definition, giving the derivative its own study identity. It contains no copied rank/suit facts. It is neither a DODGE document nor an approved schema/DSL. The existing resolver is reused rather than weakened or forked. A source revision change requires explicit review and updated pins/tests, not automatic repinning.

Base: DODGE master eb10c28d692ea90303be530e59ba63c959c6538a, document standard-52-card-deck.reference-example, collection standard-deck. Source paths are the sibling standard-52-card-deck directory, its standard-52-card-deck.dodge.json and data/standard-52-card-catalog.json. The manifest pins the catalog ID/version/SHA-256 and document SHA-256; the resolver Git blob is also checked. The revision identifies the source snapshot, not the eventual PR commit. TheFountain conformance pin 978700d is separate.

The resolver first verifies the pinned parent bytes and runs the original strict Standard 52 resolver, then checks the derivative's exact count, membership, uniqueness, order and lineage pins. The resulting neutral JSON includes study_id, lineage, dodge_version, component, card_back, behaviors, and ordered cards with original source_ref and source_position. Position is derivative-local; all other card facts remain from the source. Inherited shuffle and draw without replacement to abstract player-hand are declarations, not demonstrated target support. No actual hand owner or runtime binding is created. This payload is a study handoff, deliberately not labeled a standard resolved scene or Web export.

## Reproduce

From repository root (Python 3.12+):

    python -m pip install -r draft/v0.2.1/examples/standard-52-card-deck/requirements.txt
    python -B draft/v0.2.1/examples/standard-52-card-deck/validate.py
    cd draft/v0.2.1/examples/eight-card-study
    python -B -m unittest -v
    python -B study.py --out /tmp/eight-first.json
    python -B study.py --out /tmp/eight-second.json
    cmp /tmp/eight-first.json /tmp/eight-second.json
    sha256sum /tmp/eight-first.json

The first validator is the full parent schema/export-contract and semantic check; run it before acceptance. Each derivative resolution independently runs the pinned parent resolver's domain checks. Study-specific validation is Python, not generic DODGE core conformance. Do not claim a G-level. Outputs belong in a temporary directory, not published Hub builds.

## Observed local evidence

Python 3.13.5, disposable source subset, not full checkout: direct Git clone failed DNS. Catalog and document reconstructed from pinned generator facts and resolver transcribed; all three match live Git blob IDs respectively 428d7f4a5ce64754dd2a6aaafc97a24d95fb503e, 9011509ac83f1569d30e0a66d0da0aac1a1181aa, 6e6d758ad3eb4228df8e3ecb8c0f1c6e6c1369be. Document/catalog SHA-256 match selection.json. Executed unittest -v: 5 tests, all OK, including 9 invalid selection/pin subcases and 3 source-byte drift subcases; original resolver rejects eight, unchanged. Executed CLI twice and cmp: identical output SHA-256 446bcbc5c0b52f5cf8f6b0dd4996e4e09c76e299bcbc958aaa34d8b76a4880a4. Tested code blobs: selection.json a95e210030624841818cadbccfdb9356473003f7; study.py 7805a630fd1a76db86b6a374a0ef171142b36f97; test_study.py 0bc3855448959c62d27cb0e6d61d8c1524cd8021. Verify these at the PR head. Full parent schema/export validation was not rerun locally; existing Hub PR workflow runs the parent validator, not this new suite. Full checkout replay of the commands above is the remaining acceptance evidence.

| Action (fixture only) | A remaining | B remaining | Parent definition |
| --- | ---: | ---: | ---: |
| Create separate piles | 8 | 8 | 52 |
| Draw A♣ from A | 7 | 8 | 52 |
| Reverse A's remaining order (recorded permutation) | 7 | 8 | 52 |
| Deplete A, all eight identities drawn exactly once | 0 | 8 | 52 |
| Reject extra draw, unchanged A state | 0 | 8 | 52 |
| Reset A to declared order, empty drawn list | 8 | 8 | 52 |

Tests also reject an invalid reorder without mutation, compare all facts against the parent, and check B, neutral definition and source bytes remain unchanged. Reversal demonstrates isolated reorder, not a production shuffle policy, statistical randomness or hand ownership. StudyPile stores fixture-local remaining/drawn IDs; A and B are distinct occurrences of the same recipe, not distinct catalog identities.

## Checkpoint and Phase 2C handoff

TheFountain main 30bc477e24fceb869ea321c8b5bdbe48c8a5868e: #212, #216, #217 merged, #214/#215 closed; #213/#218/#219/#220 open with no replies at initial check. Phase 1 guide/audit accepted; examples there remain proposals. Edition 8 portable uploads match accepted live blobs (five supplied, WORK.md read live); CURRENT_STATE is stale. #206/#210 independent drafts, no submitted reviews/threads at check. No DODGE PR open at initial check. DODGE #5 (Deck builder, no body/replies) is the upstream coordination point for derivation/lineage; #31 is conformance context. No issue edits authorized here. Shared CURRENT_STATE/index updates deferred to separately authorized TheFountain integration under #220. The Hub workflow runs validation/build on PRs, commits releases only on push to master; no workflow edits or dispatch. This draft does not register or publish the new example.

Decisions: use existing strict parent resolver and explicit example-local reference selection; reject weakening 52 completeness, copying the catalog, using export exclusions as gameplay membership, inventing a generic lineage schema or duplicating Web code. Sidecar removal/replacement criterion: Integration-approved existing/extended neutral collection derivation can represent the same identity, source pin, ordered selection and per-member lineage with equivalent negative/rebuild evidence. Until then keep it isolated; do not treat fields as shared policy.

2C candidate input: the generated neutral JSON and existing Standard 52 resolved model. Compare with #218's tested operation boundary; align identity/lineage mapping, supported declarations, explicit unsupported diagnostics and destination binding before choosing a versioned common Web payload. Do not infer support from inherited declarations. The isolated state fixture is not the shared adapter. No War, print/TTS derivative, real browser/mobile or designer playtest here.

Next action — Integration Lead reviews both exact draft heads and runs the full-checkout replay for this candidate; Engineering supplies any missing evidence. #218 is independent of #219; both tested handoffs and explicit human scope selection are hard prerequisites to #220. Resolve any mismatch in parent pins, operation support or binding before authorizing 2C. No merge or new architecture decision made by this draft.
