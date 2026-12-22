# How Talezo was built (`history/TICKET_HISTORY.md`)

This document records the engineering workflow, ticket progression, and concrete defects caught by independent audits during the construction of **Talezo v1.0**. For the artistic vision and linguistic milestones behind the language, see [PROJECT_HISTORY.md](./PROJECT_HISTORY.md). For raw experiment numbers, see [EMPIRICAL_RESULTS_LOG.md](./EMPIRICAL_RESULTS_LOG.md).

## 1. The 3-role test-first workflow

Every major deliverable in the Talezo v1.0 engineering campaign ran through a strict 3-role ticket pipeline designed to prevent self-grading and silent specification drift:

1. **Test design.** Before any implementation code or data was written, a dedicated test designer wrote a standalone acceptance test suite and verified that it failed cleanly on the current baseline (a red baseline).
2. **Implementation.** A separate builder implemented the lexicon, validator, generator, or dataset upgrade without modifying the acceptance test suite, iterating until every test exited 0.
3. **Independent audit.** A fresh auditor independently re-ran the test suite, checked for circular validation or hidden shortcuts, inspected edge cases against the language specification, and wrote a verification report.

For subjective qualities that deterministic parsers cannot measure (such as conversational naturalness, deictic grounding, and avoidance of English calques), the pipeline added a two-pass blind LLM audit across two distinct model families, reconciled mathematically by `evaluation/score_blind_audits.py`.

## 2. Track-by-track engineering progression

### Track A: Dictionary v2 and typed lexical properties (`T-A0` to `T-A5`)

The earliest lexicon stored only short English glosses. Track A replaced it with a 23-column typed lexicon specifying part-of-speech kind, valency, allowed argument frames, semantic domain, contrast pairs, and validated example sentences:

- **`T-A0`:** Locked the 23-column schema and established a standalone schema/example test suite (red baseline with 608 errors on the initial 55-row draft).
- **`T-A1` to `T-A4`:** Drafted and audited all 486 Beta 1.6 roots in four domain batches (identity, conscience, feelings, basic actions, communication, numerals, knowing/certainty, information processing, qualities, space, time, and setting), enforcing non-metabolic agent ontology and zero human-work metaphors.
- **`T-A5`:** Verified all computed columns and synchronized the lexicon with Specification Appendix B with 0 mismatches.

### Track B: Deterministic validator and audit suite (`T-B1` to `T-B3`)

Track B turned the prose specification into executable, zero-dependency Python verification tools:

- **`T-B1`:** Built `evaluation/validator.py` covering every construction (be-predicates, possession, `duhisha` quotations, comparisons, `gideshi` topics, bare numerals, Q&A, 2-syllable names, `redale` veiled speech, `zuchema` compact expansion, and `difrasismo` pairs), verified against 850/850 positive and negative golden vectors.
- **`T-B2`:** Built `evaluation/audit_suite.py` and `language/STYLE_RULES_v1.0.md`, adding lossless parse-gloss-text round-trip checks, D41 state-to-source evidential enforcement, D63 genderless-by-default screening, and lexicon valency plausibility checks (39/39 planted-defect detections).
- **`T-B3`.** Upgraded the specification, lexicon, and validator for Beta 1.7 additions: Colab-verified GF(16) spoken hexadecimal (`D69`), two-tier overt cryptography (`D68`), 3-level lexical confidence (`D67`), and single-level `dishega` relative clauses (`D70`).

### Track C: Synthetic corpus and multi-model organic curation (`T-C1` to `T-C3d`)

Early pilot runs showed that naive synthetic data produced held-out leakage, memorizable denoising pairs, and English-like sentence templates. Track C rebuilt data generation from the ground up and added an organic multi-model corpus:

- **`T-C1` and `T-C2`:** Built a strict corpus acceptance gate (zero leakage, zero duplicates, coherent Q&A, D41 source accuracy, remapped glossary practice, 25% clean denoising, balanced `shi` frequency, and full construction coverage), then rewrote the synthetic generator directly on Dictionary v2 properties.
- **`T-C3a` and `T-C3b`:** Packaged a self-contained reference pack and collected raw multi-turn dialogues across 18 frontier models covering 14 genres and 9 registers.
- **`T-C3c`:** Built `tooling/audit_organic_intake.py` to run deterministic validation and failure forensics before discarding bad records, separating genuine specification friction from model hallucinations.
- **`T-C3d`:** Executed a two-pass blind pragmatic audit of 60 anonymized multi-turn records across two frontier model families (Pearson `r = 0.853`, binary DROP agreement `86.7%`). Top-scoring models (combined mean >= 4.30, 0 drops) then produced the Wave 2 gold expansion, bringing `datasets/train_organic_curated.jsonl` to 488 validated dialogues (3,420 turns, 3,963 utterances, and 6,352 chat rows).

### Track D: Cloud GPU acoustic, tokenizer, and research validation (`T-D1`, `T-D2`, `T-D5`)

Track D tested post-battery additions under real acoustic and tokenizer constraints using `tooling/acoustic_and_tokenizer_benchmark_colab.ipynb`:

- **`T-D1`.** Ran `Kokoro-82M` through `room_10db` into 6-language `Whisper large-v3-turbo` on 90 post-battery roots (1,620 trials), 30 candidate 2-syllable names (540 trials), and a 4-way spoken numeric base shootout (8,640 trials). Three colliding roots and seven colliding names were pruned. Three-syllable hexadecimal roots (`base16_roots`) doubled Base-10 throughput (`3.61 bps` vs `1.76 bps`) and locked `D69` with a GF(16) checksum.
- **`T-D2`:** Benchmarked `Qwen/Qwen3.5-9B` and `google/gemma-4-12b-it` tokenizers on 200 balanced utterances. Standard Talezo averaged `1.32x` to `1.37x` English with `96.8%` to `100.0%` single-token coverage on the 93 CV syllables, proving no tokenizer surgery was needed.
- **`T-D5`:** Updated the multi-agent interaction research brief (`research/multi_agent_interaction_update.md`) with latent-handoff safety findings and autonomous loop dynamics, tracing them directly to Talezo's discourse and coordination vocabulary.

### Track E: Talezo v1.0 release and multilingual dataset upgrade (`T-E1` and v1.0 upgrade)

Track E consolidated the language into **Talezo v1.0**:

- Coined the final two roots: endonym **`talezo`** (Root #496, `D71`) and relational native concept **`fehufu`** ("living identity-graft", Root #497, `D73`), bringing the lexicon to 497 validated roots.
- Added the 6-language multilingual lexicon (`language/talezo_dictionary_v1_0_multilingual_6lang.csv`, 5,964 populated cells across `en`, `es`, `fr`, `it`, `ja`, `zh`) and the 27-entry Rosetta Stone (`language/ROSETTA_STONE_6lang.md`, `D72`).
- Added ephemeral session handles (`D74`) and dual-channel alphanumeric codes (`D75`): inline backtick literals for text and the maximally separated 26-root `PHONETIC_ALPHABET_26` for speech.
- Scaled the deterministic training and evaluation datasets via `tooling/generate_synthetic_corpus.py`: 35,000 synthetic records (29,000 English/core + 6,000 5-language), 3,000 defect-contrastive DPO pairs, 4,000 multilingual replay rows, and 2,400 held-out evaluation records, verified by `tooling/self_tests/test_corpus_acceptance.py` (15/15 PASS).

### Track V1: 8-stage verification suite and clean official repository

The final track assembled the zero-dependency 8-stage post-training verification suite (`evaluation/layer1_grammar.py` through `evaluation/layer6_register_anti_translationese.py`, `evaluation/run_all_validators.py`, `evaluation/build_gold_baseline.py`, `evaluation/blind_audit_pass1_rubric.md`, `evaluation/blind_audit_pass2_reconciliation.md`, and `evaluation/score_blind_audits.py`), froze the empirical baseline in `evaluation/gold_baseline_v1_0.json`, verified 53/53 unit tests in `tooling/self_tests/test_validation_suite.py`, and sealed the clean official repository with `MANIFEST.json`.

## 3. Concrete bugs caught by blind audits and empirical checks

Several subtle defects only surfaced because independent audits and empirical benchmarks checked the system from outside the builder's assumptions:

1. **Deictic pronoun-echo across turns:** During the two-pass blind pragmatic audit (`T-C3d`), auditors noticed that weaker models echoed `biletiga` ("I") back as `biletiga` in the next turn instead of shifting perspective to `lufopiga` ("you"). This passed surface grammar checks because both sentences were syntactically valid. **Fix:** Added a dedicated deictic pronoun-echo detector in `evaluation/layer5_discourse_coherence.py` (now measuring `1.79%`, or 4 of 223, on the gold baseline) and generated explicit contrastive DPO pairs in `datasets/train_dpo.jsonl` that penalize pronoun echo.
2. **Narrow valency and modifier-predicate `pa` leaks (`M_PRED pa`):** Organic intake forensics (`T-C3c`) revealed that models frequently attached direct-object `pa` arguments to intransitive modifier predicates (`M_PRED`) or used roots outside their declared valency frames. **Fix:** Added strict `mpred_illegal_pa` screening in `evaluation/layer1_grammar.py` and valency plausibility verification in `evaluation/audit_suite.py`, reducing `M_PRED pa` leaks to 0 across all 488 curated dialogues.
3. **Backtick literal false positives (`D75`):** When inline alphanumeric codes (such as `` `A7F2`pa ``) were added in Talezo v1.0, initial OOV and English-leak checks misclassified valid backtick literals as foreign-language leakage. **Fix:** Updated the tokenizer and Layer 1 leak scanner (`evaluation/validator.py` and `evaluation/layer1_grammar.py`) to parse and validate D75 backtick payloads (verifying case-safe ASCII content and legal role suffixes) before running OOV/English checks, achieving 342/342 valid backtick codes with 0 false positives.
4. **Phonetic-alphabet nominal limits (`D75`):** The 26-root spoken phonetic alphabet (`PHONETIC_ALPHABET_26`) was chosen by greedy max-min E1 acoustic separation (`min_E1 = 4.650`, disjoint from `HEX_DIGITS_16`), which drew roots from several lexical categories rather than nouns alone. Strict part-of-speech checks initially rejected non-noun roots when used as spoken letter names. **Fix:** Updated `evaluation/validator.py` and `evaluation/audit_suite.py` to recognize spoken spelling frames and allow all 26 phonetic-alphabet roots as letter tokens while preserving strict part-of-speech checks everywhere else.
5. **Speaker-name drift (`speaker_name_mutation`):** Wave 2 organic intake caught subtle edit-distance-1 mutations of 2-syllable speaker names mid-dialogue (for example, `mira` drifting to `mila`). **Fix:** Added an automated edit-distance-1 speaker-name mutation guard in `evaluation/layer1_grammar.py` and `tooling/ingest_organic_batch.py`, eliminating name drift across the curated corpus.
6. **Negative token savings from per-utterance `zuchema`:** The Colab tokenizer benchmark (`T-D2`) showed that repeating the `zuchema` marker on every single sentence actually increased token count (`-3.33%` on Qwen3.5 and `-1.32%` on Gemma 4). **Fix:** Changed `zuchema` from per-sentence to block-scoped (`zuchema;` header over `N >= 2` utterances), amortizing header overhead for positive net savings.
