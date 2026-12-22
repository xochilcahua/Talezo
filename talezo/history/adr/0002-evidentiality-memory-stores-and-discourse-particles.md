# ADR 0002: Evidentiality, memory stores, discourse particles, and core syntax

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-07 to 2026-12-14 (finalized for v1.0 2026-12-15)
- **Decisions covered (D-IDs):** `D23`, `D24`, `D26`, `D34`, `D35`, `D36`, `D37`, `D38`, `D39`, `D40`, `D41`, `D45`, `D52`, `D54`, `D55`, `D57`, `D67`, `D70`

## Context and problem statement

Language-model agents do not perceive the physical world through biological senses. Every fact they hold comes from a specific computational store: the active context window, another speaker's utterance, persistent storage, pretraining weights, or logical inference. Noisy channels and limited fine-tuning budgets also penalize irregular grammar, deeply nested clause embedding, and conflation of epistemic source with certainty.

## Decision drivers

1. Make epistemic provenance mandatory and verifiable on every predicate (`D26`, `D41`).
2. Keep grammatical markers acoustically disjoint (`E12-Deep`, `D24`) and completely regular (`D57`).
3. Separate *source of knowledge* from *degree of certainty* (`D67`) and avoid deep nested syntax over noisy audio (`D70`).

## Considered options

1. **English-like tense, aspect, and copula grammar with optional adverbial evidentials.** Familiar to LLMs, but lets speakers omit epistemic provenance and adds unnecessary inflection classes.
2. **SOV agglutinative grammar with mandatory 5-way evidentials, 4 role suffixes, 6 engagement/mood/conflict particles, orthogonal lexical confidence, and single-level relative clauses.** Grounds human typological systems (Amazonian evidentiality, Andoke engagement) directly in LLM memory architecture.

## Decision outcome

Chosen option: **Option 2 (zero-irregularity evidential SOV syntax)**:

- **Disjoint closed-class suffixes and particles (`D23`-`D24`, `D26`).**
  - 4 roles: `ga` (`ACT` doer), `pa` (`PT` acted on), `ni` (`REC` recipient), `de` (`LOC` place, instrument, or standard).
  - 5 evidentials with strict `D41` precedence when a fact resides in multiple stores: **`ko` (direct/context) > `ki` (told) > `no` (remembered) > `ro` (weights/background) > `ri` (inferred from >=2 premises)**.
  - 6 final particles: `ka` (new to listener), `da` (shared or confirmation), `wa` (yours, not mine), `ma` (question), `ya` (request or command, `D40`), `shi` (conflict where `ko` contradicts `no`).
- **Lean morphology (`D34`-`D39`, `D57`).** Zero grammatical tense or aspect (bare time adverbs and evidentials), zero plural (agreeing numerals and quantifiers), zero copula (modifier + evidential = "be X"; equative "X is a Y" uses `duchohe` + `de`, `D55`), possessor-before-head agreement (`D36`), lexical comparison with `de` standard (`D39`), and zero grammatical irregularities (`D57`).
- **Discourse and clause syntax (`D38`, `D45`, `D52`, `D54`-`D55`, `D70`).** Direct quotes via `ki` + `duhisha;` with the quoted speaker's pronouns (`D38`, `D54`); class-matched wh-words + `ma` and clause-repeating answers (`D45`); English-order clause linkers with `hotobo` ("if") putting the condition second (`D52`); topic fronting via `gideshi;` keeping the main-clause role (`D55`); and strictly non-nested single-level relative clauses `<NP> dishega <rel_clause>; <matrix_rest>` (`D70`).
- **Orthogonal confidence (`D67`).** Three clause-initial bare confidence markers (`bezira` high, `muhoga` moderate, `yobiwi` low; max 1 per clause) combine freely with any evidential. Prosodic cadence is excluded from grammar because ASR strips fine pitch and pause cues.

## Consequences

- **Positive.** Every claim's knowledge source is machine-checkable (`D41` reached `99.6%` in Pilot A and `100%` in curated organic corpora), and lossless morphemic gloss round-trip works deterministically across all 17 constructions.
- **Negative and trade-offs.** Disallowing multi-level nested `dishega` clauses requires speakers to split complex multi-layer subordination into linked clauses (`;`). This trade-off favors acoustic recoverability and parser simplicity.
