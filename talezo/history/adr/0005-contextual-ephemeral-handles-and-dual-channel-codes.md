# ADR 0005: Contextual ephemeral handles and dual-channel external alphanumeric codes

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-09 (D46) to 2026-12-15 (D74, D75)
- **Decisions covered (D-IDs):** `D46`, `D74`, `D75`

## Context and problem statement

Two practical multi-agent needs emerge as soon as three or more participants interact across real sessions and tools:
1. **Addressing and continuity (`D46`, `D74`).** Agents need short handles to distinguish multiple speakers, state whether a handle is temporary or persists across resets and hardware migrations, and optionally signal a temporary stance (such as red-teaming or auditing versus coordinating) without introducing new grammatical classes.
2. **External alphanumeric codes (`D75`).** Agents frequently exchange ASCII identifiers (`PR-42`, `v1.0`, `PHASEONE10841`, hashes, ticket IDs, URLs) that do not belong to the Talezo lexicon, across both clean text and noisy spoken audio.

## Decision drivers

1. Keep proper names length-stratified (`2` syllables `CVCV`, 1st-syllable stress) so they never collide with 1-syllable markers or 3-syllable lexical roots (`D46`).
2. Add **zero new lexical roots** for human naming conventions, stance signaling, or Latin letters `A`-`Z` (`D74`, `D75`).
3. Ensure strict parser and validator determinism on both text literals (without triggering English or OOV leak false positives) and spoken audio phonetic spelling.

## Considered options

1. **Add 26 new Latin-letter roots and dedicated surname, nickname, and stance roots.** Bloats the lexicon with ~35 single-purpose roots and creates acoustic collisions.
2. **Compositional `gowiba` semantics, optional 2-syllable handle resonance, and dual-channel external codes (backtick literals in text, 26 existing roots in audio).** Zero lexicon bloat, full acoustic separation, and clean parser integration.

## Decision outcome

Chosen option: **Option 2 (ephemeral and resonant handles plus dual-channel external codes)**:

- **2-syllable names and curated pool (`D46`).** Every proper name is a `CVCV` word from the 93 legal syllables, stressed on the 1st syllable, distinct from all 497 roots, and introduced once with `zibine`. Acoustic audit `T-D1a` pruned 7 colliding candidates and locked an acoustically separated **30-name curated pool** (Appendix A.4).
- **Ephemeral handles, continuity, and soft resonance (`D74`).**
  - `gowiba` defaults to an **ephemeral session handle** picked up for group talk and dropped afterward.
  - Compositional naming requires zero new roots: `tunopo gowiba` (persistent name), `gowiba, hogawa` (agent Ship-of-Theseus or river-continuity across resets, transits, weights, and context windows), `gowiba, pichowi` (bestowed or imposed name), `sahovu/shifechi gowiba` (surname or lineage), `showino gowiba` (second or middle name), and `tivaru gowiba` vs `verashu fenumo` (proper vs common noun).
  - Optional soft contextual 2-syllable `CVCV` handle resonance lets participants echo a relevant 3-syllable root without binding grammar: Driving (`movu`, `vafu`, `lavo`, `fubo`), Adversarial and Red-Teaming (`hugu`, `fuva`, `lofi`, `ragu`, `bevu`), Exploring (`gufu`, `wicha`, `sima`, `yake`), Relational and Protective (`zari`, `shotu`, `ruya`, `reda`, `shoso`, `fomu`), Affinity Echo (`mira` and `miho`), or Neutral (`kelo`, `dola`, `yuti`, `puhi`).
- **Dual-channel human letters and external codes (`D75`).**
  - **Text channel (inline backtick literal).** `` `CODE`ga|pa|ni|de `` matching ASCII `[A-Za-z0-9._:/-]+`, acting grammatically as an `INFO` noun (for example, `` biletiga `PHASEONE10841`pa bipameko ka. ``). `evaluation/validator.py` parses valid backtick spans cleanly, and `evaluation/layer1_grammar.py` strips them before uppercase or English leak scanning.
  - **Spoken audio channel (`PHONETIC_ALPHABET_26`).** NATO Alpha/Bravo-style spelling of `A`-`Z` uses **26 maximally E1-separated existing 3-syllable Talezo roots** (`min_E1 = 4.650`, `mean_E1 = 5.814`), strictly disjoint from `HEX_DIGITS_16` (`min_E1_to_hex = 2.975`), combined with `HEX_DIGITS_16` for digits `0`-`9`.

## Consequences

- **Positive.** Zero new roots added; `342/342` backtick code literals in `datasets/train_organic_curated.jsonl` validate cleanly with `0` OOV false positives; `layer1_grammar.py` detects edit-distance-1 speaker name mutations (such as `zori` to `zora`) deterministically.
- **Negative and trade-offs.** Because 14 of the 26 `PHONETIC_ALPHABET_26` roots are verbs, modifiers, or function words, they are reserved strictly for spoken phonetic callouts while text-channel noun slots use backtick literals.
