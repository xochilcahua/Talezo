# ADR 0008: Multilingual grounding, dataset architecture, and 8-stage verification suite

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-09 to 2026-12-15
- **Decisions covered (D-IDs):** `D30`, `D42`, `D43`, `D44`, `D72`

## Context and problem statement

Pilot A (`D43`-`D44`) and early zero-shot evaluation (`D30`) established three empirical lessons:
1. Untrained zero-shot receiver tests measure nothing (`D30`), and held-out lexical generalization is unlearnable without an in-prompt glossary (`D42`).
2. Pure synthetic data teaches formal grammar cleanly, but produces repetitive register and risks English-calque "translationese" without multi-model organic discourse and contrastive negative examples.
3. **The Voynich Caveat.** Formal parsers catch syntax bugs, and quantitative linguistic metrics catch neural repetition loops, yet statistical naturalness alone never proves semantic accuracy or pragmatic honesty. The Voynich manuscript satisfies Zipf and Heaps laws without transparent meaning.

## Decision drivers

1. Ground Talezo across all six acoustic and installation languages (`EN`, `ES`, `FR`, `IT`, `JA`, `ZH`; `D72`).
2. Separate foundation synthetic coverage, curated multi-model organic idioms, defect-contrastive preference pairs, general-capability replay, and zero-leakage held-out evaluation cleanly.
3. Build a zero-dependency, reproducible verification suite combining deterministic quantitative linguistics with independent cross-family blind LLM auditing.

## Considered options

1. **English-only synthetic corpus plus a single grammar parser check.** Fast to generate, but collapses into monotone translationese and fails to detect pragmatic or evidential hallucinations.
2. **6-language grounding, multi-split dataset architecture, and an 8-stage deterministic and blind-LLM verification suite.** Combines formal grammar, quantitative linguistics, stylometry, discourse coherence, anti-translationese diagnostics, and formal inter-rater blind auditing.

## Decision outcome

Chosen option: **Option 2 (multilingual grounding, multi-split data, and 8-stage verification)**:

- **6-language parallel reference (`D72`).** Shipped `language/talezo_dictionary_v1_0_multilingual_6lang.csv` (`497 x 6`, `5,964/5,964` cells filled) and `language/ROSETTA_STONE_6lang.md` (`27` verified entries x `6` languages), plus `6,000` 5-language training pairs in `datasets/train_synthetic.jsonl` and `1,000` 5-language reasoning records in `datasets/replay_en.jsonl`.
- **Multi-split dataset architecture (`datasets/`).**
  - `train_synthetic.jsonl` (`35,000`): full coverage of all 17 constructions, D69-D75 additions, denoise, glossary coinage (`D42`), and 6-language pairs.
  - `train_organic_curated.jsonl` (`488` dialogues, `3,963` utterances across 14 genres and 9 registers) plus `train_organic_curated_chat.jsonl` (`6,352` chat pairs), curated from Wave 1 (`T-C3d` 18-model blind audit, `r = 0.853`) and Wave 2 gold models.
  - `train_dpo.jsonl` (`3,000` pairs = `375 x 8` real defect classes: `english_codeswitch`, `evidential_mismatch`, `grammar_valency_error`, `hex_checksum_corrupt`, `pronoun_echo`, `speaker_name_mutation`, `sycophancy_henozi`, `translationese_monoculture`).
  - `replay_en.jsonl` (`4,000` = `3,000` EN + `1,000` ES/FR/IT/JA/ZH) plus `heldout/` (`2,400` zero-leakage eval records across 4 splits and `heldout_manifest.json`).
- **8-stage post-LoRA verification suite (`evaluation/`, pure Python 3 stdlib).**
  - **Stages 1-6 (deterministic).** Layer 1 hard correctness (parser, plausibility, lossless round-trip, D63 genderless, D69 hex, D75 codes, speaker-name mutations, `M_PRED pa`, OOV leaks); Layer 2 macro linguistic laws (Zipf, Heaps, Menzerath-Altmann, Montemurro-Zanette); Layer 3 lexical richness (MTLD, Yule's K, Distinct-1/2/3, hapax, vocab coverage); Layer 4 stylometry and degeneration vs. frozen `gold_baseline_v1_0.json` (34-marker Cosine Delta, JSD, zlib CR, NCD, Self-BLEU-4); Layer 5 discourse coherence (Barzilay-Lapata Entity Grid, TAACO overlap, `ma` Q&A adjacency, pronoun-echo); Layer 6 register separation and anti-translationese (native density, non-`ko`, `shi`, skeleton entropy, bare SOV rigidity, multi-genre register separation).
  - **Stages 7-8 (cross-family blind LLM audit and reconciliation).** Stratified anonymized export (`blind_sample.jsonl` and `blind_key.json`), Pass 1 and Pass 2 calibrated blind rubrics across distinct model families, and deterministic IAA scoring (`score_blind_audits.py`: Pearson `r`, Cohen's kappa, Quadratic kappa, Krippendorff's alpha) emitting a `SHIP`, `ITERATE`, or `REJECT` gate.

## Consequences

- **Positive.** End-to-end zero-dependency reproducibility (`53/53` unit tests and `15/15` dataset acceptance checks PASS); guards simultaneously against syntax errors, repetition collapse, translationese, and Voynich-style semantically hollow fluency.
- **Negative and trade-offs.** Maintaining strict zero-leakage held-out roots (`60` roots in `heldout_manifest.json`) requires keeping `tooling/generate_synthetic_corpus.py` and `evaluation/gold_baseline_v1_0.json` synchronized whenever new curated organic batches are ingested via `tooling/ingest_organic_batch.py`.
