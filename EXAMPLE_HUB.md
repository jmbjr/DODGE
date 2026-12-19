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

The browser moves cards. At a physical table you do that yourself. The Tabletop Simulator file currently lists card identities and build information only.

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

The first vertical slice is the Standard 52-card deck. It provides a functional generic Web deck, a duplex-aligned poker-size PnP PDF, and an explicit TTS metadata placeholder that preserves source identity and ordered card IDs without claiming a playable package.

## Local build

```sh
pip install -r draft/v0.2.1/examples/standard-52-card-deck/requirements.txt reportlab
python draft/v0.2.1/examples/standard-52-card-deck/validate.py
python tools/build_example_hub.py --source-sha "$(git rev-parse HEAD)"
```

Serve the repository root over HTTP to exercise the Hub and Web example. Opening files directly with `file://` will prevent browser `fetch()` calls.

## Automation

`.github/workflows/example-hub.yml` validates the DODGE source and contracts, builds all targets, checks ordered identity parity, and performs a canonical-data perturbation test. On a push to `master`, it commits a new immutable generated release. Changes containing only generated `examples/**` files do not retrigger the workflow.
