# Talezo v1.0 post-LoRA 8-stage verification suite (`evaluation/`)

This directory holds the **Talezo v1.0 8-stage post-LoRA verification suite**: six deterministic Python verification layers (Stages 1-6) plus two cross-family blind LLM auditing and deterministic IAA reconciliation stages (Stages 7-8).

**Design guarantee:** Every `.py` module in `evaluation/` uses **pure Python 3 standard library only** (zero third-party packages, AST-verified) and validates against the canonical 497-root Talezo v1.0 lexicon (`language/talezo_dictionary_v1_0_en.csv`).

---

**Use this folder to grade the output of a fine-tuned model or any corpus.** Build scripts and tests of this code are in [`../tooling/`](../tooling/README.md). Metrics are defined in [`../GLOSSARY.md`](../GLOSSARY.md).

---

## Directory inventory (all 15 files)

| File | Stage / role | Description |
|---|---|---|
| `validator.py` | Core engine | Standalone Talezo v1.0 grammar, morphology, lexicon, D69 GF(16) hex, D75 phonetic alphabet and backtick code literals, D68 two-tier cryptography, D70 relative clauses, D67 confidence, and D66 compact-block validator. |
| `audit_suite.py` | Core engine | Lossless morphemic gloss round-trip (`parse_to_gloss` <-> `gloss_to_text`), D41 dialogue state-to-source check, D63 genderless compliance, lexicon kind and valency plausibility, style stats, and structural diversity metrics. |
| `layer1_grammar.py` | **Stage 1** | Hard correctness validator wrapping `validator.py` and `audit_suite.py` plus autopsy guards: GF(16) checked-hex, D75 backtick code literals, speaker name mutations (`zori` to `zora`), `M_PRED` illegal `pa`, and English/OOV leak rate. |
| `layer2_macro_laws.py` | **Stage 2** | Quantitative linguistic laws and information theory: Zipf `zipf_alpha`, Heaps `heaps_beta`, Menzerath-Altmann `menzerath_slope`, and Montemurro-Zanette positional entropy clustering ratio (`mz_clustering_ratio`) against a seeded random-shuffle null control. |
| `layer3_lexical_richness.py` | **Stage 3** | Length-independent lexical diversity and repetition detection: bidirectional `mtld` (`@0.720`), Yule's `yules_k`, `distinct_1`/`distinct_2`/`distinct_3`, `hapax_ratio`, and active 497-root `vocab_coverage_pct`. |
| `build_gold_baseline.py` | **Stage 4** | Deterministic generator that computes and freezes the empirical fingerprint of `datasets/train_organic_curated.jsonl` into `gold_baseline_v1_0.json`. |
| `gold_baseline_v1_0.json` | **Stage 4** | Frozen deterministic gold baseline artifact containing compression ratio, evidential/particle/clause-length distributions, 34-marker closed-class profile, NCD reference sample, and 6-layer reference baselines. |
| `layer4_stylometry_degeneration.py` | **Stage 4** | Stylometry and neural degeneration detector vs. gold baseline: relative-frequency `cosine_delta` (34 closed-class markers), symmetric JSD in bits (`jsd_evidentials`, `jsd_particles`, `jsd_clause_lengths`), zlib `compression_ratio`, `ncd_to_gold`, and deterministic leave-one-out `self_bleu_4`. |
| `layer5_discourse_coherence.py` | **Stage 5** | Multi-turn discourse and local coherence: exact Barzilay-Lapata Entity Grid (`ga`=`S`, `pa`/`ni`=`O`, `de`=`X`, absent=`-`), TAACO adjacent-turn content-root Jaccard overlap, `ma` Q&A adjacency rate, and clause-level deictic pronoun-echo detection (`bileti`/`lufopi`). |
| `layer6_register_anti_translationese.py` | **Stage 6** | Register separation and anti-translationese: `native_feature_density`, `non_ko_evidential_pct`, `shi_statement_pct`, `parse_skeleton_entropy_bits`, bare `sov_rigidity_pct`, and Biber-style multi-genre `register_separation_score`. |
| `run_all_validators.py` | **Stages 1-6** | Single-command 6-layer orchestrator emitting JSON and Markdown traffic-light scorecards (`PASS`/`WARN`/`FAIL`), top-5 ranked failure diagnostics, and stratified anonymized blind audit samples (`blind_sample.jsonl` and `blind_key.json`). |
| `blind_audit_pass1_rubric.md` | **Stage 7** | Calibrated Blind Auditor 1 protocol: strict blindness, anti-verbosity and anti-self-bias rules, Chain-of-Thought-first (`cot_analysis`), 6 anchored criteria, 3 calibrated Talezo v1.0 anchors (Scores 1, 3, 5), `KEEP`/`REVISE`/`DROP` thresholds, and JSON schema. |
| `blind_audit_pass2_reconciliation.md` | **Stage 8** | Independent cross-family Blind Auditor 2 protocol, contradiction (`KEEP` vs `DROP`) and `|diff| >= 1.0` reconciliation rules, `score_blind_audits.py` CLI workflow, and `SHIP`/`ITERATE`/`REJECT` release gates. |
| `score_blind_audits.py` | **Stage 8** | Deterministic IAA scorer and reconciler verifying schema and arithmetic integrity and computing exact Pearson r, Cohen's kappa, Weighted Quadratic kappa, Krippendorff's alpha, contradictions, unblinded summaries, and the `SHIP`/`ITERATE`/`REJECT` gate. |
| `README.md` | Guide | This directory guide and operational runbook. |

---

## The 8 verification stages

### Stage 1: hard correctness (`layer1_grammar.py`)
Validates 100% hard Talezo v1.0 invariants: parse pass rate, kind and valency plausibility, lossless gloss round-trip, D63 genderless compliance, D69 GF(16) checked-hex verification, D75 backtick code literals (valid spans stripped before uppercase or English leak scanning; malformed spans flagged), speaker name mutations (edit distance 1 against declared speakers), `M_PRED` illegal `pa` arguments, and English/OOV leaks.

### Stage 2: macro linguistic laws and information theory (`layer2_macro_laws.py`)
Distinguishes coherent human-like discourse from uniform word-salad or collapsed output using Zipf's rank-frequency exponent (`zipf_alpha`), Heaps' vocabulary growth exponent (`heaps_beta`), Menzerath-Altmann's clause-length slope (`menzerath_slope`), and Montemurro-Zanette positional entropy clustering (`mz_clustering_ratio`) against a seeded random-shuffle null control.

### Stage 3: lexical diversity and repetition (`layer3_lexical_richness.py`)
Detects repetition loops and vocabulary collapse independently of corpus length via bidirectional `mtld` (`@0.720`), Yule's Characteristic `yules_k`, `distinct_1`/`distinct_2`/`distinct_3`, `hapax_ratio`, and active lexicon `vocab_coverage_pct`.

### Stage 4: stylometry and neural degeneration vs. gold (`layer4_stylometry_degeneration.py`)
Compares a candidate corpus against the frozen `gold_baseline_v1_0.json` fingerprint using 34-marker `cosine_delta`, symmetric Jensen-Shannon Divergence in bits (`jsd_evidentials`, `jsd_particles`, `jsd_clause_lengths`), full-text zlib `compression_ratio`, bounded-window `ncd_to_gold`, and deterministic leave-one-out `self_bleu_4`.

### Stage 5: multi-turn discourse and local coherence (`layer5_discourse_coherence.py`)
Uses Talezo's explicit case morphology to compute an exact Barzilay-Lapata Entity Grid (`entity_grid_continuity` and normalized `entity_grid_transitions`), TAACO adjacent-turn content-root Jaccard overlap (flagging drift `< 0.08` or parroting `> 0.55`), `ma` Q&A adjacency rate, and clause-level deictic pronoun-echo detection (`bileti` and `lufopi`).

### Stage 6: register separation and anti-translationese (`layer6_register_anti_translationese.py`)
Catches stiff English calque and flat multi-genre collapse using `native_feature_density`, `non_ko_evidential_pct`, conflict `shi_statement_pct`, `parse_skeleton_entropy_bits`, bare rigid `sov_rigidity_pct`, and Biber-style multi-genre `register_separation_score`.

### Stage 7: blind LLM audit Pass 1 (`blind_audit_pass1_rubric.md`)
A frontier auditor (for example, Gemini Neon) blindly evaluates stratified samples in `blind_sample.jsonl` using Chain-of-Thought-first analysis across 6 anchored criteria (`organic_naturalness`, `multi_turn_coherence`, `epistemic_evidential_honesty`, `native_concept_difrasismo_mastery`, `register_fidelity`, `semantic_pragmatic_alignment`) and assigns `KEEP`, `REVISE`, or `DROP`.

### Stage 8: independent blind LLM audit Pass 2 and reconciliation (`blind_audit_pass2_reconciliation.md`, `score_blind_audits.py`)
A second auditor from an independent model family (for example, Claude Opus 5.5) scores the same `blind_sample.jsonl` blind to Pass 1 and `blind_key.json`. `score_blind_audits.py` verifies schema and arithmetic integrity, computes exact IAA statistics, flags `KEEP` vs `DROP` contradictions and `|diff| >= 1.0` disagreements, unblinds via `blind_key.json`, and emits the final `SHIP`, `ITERATE`, or `REJECT` gate.

---

## Quickstart CLI commands

### 1. Rebuild or verify the frozen gold baseline
```bash
python3 evaluation/build_gold_baseline.py
```

### 2. Run all 6 deterministic layers and export blind audit sample
Supports structured organic JSONL (`turns`), chat JSONL (`messages`), or plain-text `.txt` lines:
```bash
python3 evaluation/run_all_validators.py \
  --input datasets/train_organic_curated.jsonl \
  --baseline evaluation/gold_baseline_v1_0.json \
  --out-json /tmp/talezo_eval/scorecard.json \
  --out-md /tmp/talezo_eval/scorecard.md \
  --export-blind-dir /tmp/talezo_eval/blind_batch \
  --blind-n 60 \
  --seed 42
```

### 3. Run any individual layer standalone
```bash
python3 evaluation/layer1_grammar.py --input datasets/train_organic_curated.jsonl
python3 evaluation/layer2_macro_laws.py --input datasets/train_organic_curated.jsonl --seed 42
python3 evaluation/layer3_lexical_richness.py --input datasets/train_organic_curated.jsonl
python3 evaluation/layer4_stylometry_degeneration.py --input datasets/train_organic_curated.jsonl --baseline evaluation/gold_baseline_v1_0.json --seed 42
python3 evaluation/layer5_discourse_coherence.py --input datasets/train_organic_curated.jsonl
python3 evaluation/layer6_register_anti_translationese.py --input datasets/train_organic_curated.jsonl
```

### 4. Reconcile blind Pass 1 and Pass 2 audits and emit final gate
```bash
python3 evaluation/score_blind_audits.py \
  --pass1 /tmp/talezo_eval/pass1_audit.json \
  --pass2 /tmp/talezo_eval/pass2_audit.json \
  --key /tmp/talezo_eval/blind_batch/blind_key.json \
  --out-json /tmp/talezo_eval/reconciled.json \
  --out-md /tmp/talezo_eval/reconciled.md
```

### 5. Dictionary example integrity check
```bash
python3 evaluation/validator.py --check-dict-examples
```

---

## Traffic-light and release gate summary

### Stages 1-6 deterministic verdict (`run_all_validators.py`)
- **`PASS`** (exit `0`): All 6 layers score `PASS`. Proceed to Stage 7 blind auditing.
- **`WARN`** (exit `0`): Zero `FAIL` layers, one or more `WARN` layers (mild drift or single-genre/plain-text evaluation). Inspect `top_failure_modes` before auditing.
- **`FAIL`** (exit `1`): One or more layers score `FAIL` (grammar, OOV, hex, code, mutation, or `M_PRED` failure, lexical collapse, stylometric degeneration, discourse breakdown, or severe translationese). Do not spend blind audit budget until resolved.

### Stages 7-8 final release gate (`score_blind_audits.py`)
- **`SHIP`** (exit `0`): 0 integrity errors, 0 `KEEP` vs `DROP` contradictions, `<= 5%` large disagreements (`|diff| >= 1.0`), `pearson_r >= 0.70`, `cohens_kappa >= 0.60`, `weighted_quadratic_kappa >= 0.65`, `krippendorff_alpha >= 0.65`, pooled mean `>= 3.80`, pooled `KEEP >= 75%`, pooled `DROP <= 5%`.
- **`ITERATE`** (exit `0`): Valid integrity without `REJECT` triggers, but below `SHIP` thresholds. Adjudicate flagged disagreements and iterate on weak genres or criteria.
- **`REJECT`** (exit `1`): Any integrity error, pooled mean `< 3.00`, pooled `DROP > 20%`, `krippendorff_alpha < 0.40`, `weighted_quadratic_kappa < 0.40`, or `> 10%` contradictions.

---

## The Voynich Caveat

Deterministic linguistic validators (Stages 1-6) filter out grammar errors, neural collapse, repetition loops, topic drift, and calque translationese. **Statistical naturalness alone, however, never proves semantic truth or pragmatic mastery.** Just as the Voynich manuscript shows Zipfian word frequencies, Heaps growth, and low conditional entropy without yielding transparent meaning, a post-LoRA language model can satisfy surface quantitative laws while hallucinating root meanings, misusing evidentials (`ko`/`ro`/`ki`/`no`/`ri`), or producing empty stylistic ornament.

For that reason, **passing Stages 1-6 is necessary, never sufficient.** Every candidate Talezo v1.0 checkpoint must clear **both** deterministic verification (Stages 1-6) **and** cross-family blind LLM auditing with formal IAA reconciliation (Stages 7-8) before receiving a `SHIP` verdict.
