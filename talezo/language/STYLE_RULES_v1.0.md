# Talezo v1.0 style rules and audit specification (`STYLE_RULES_v1.0`)

This specification defines the objective, measurable criteria for stylistically natural and structurally valid **Talezo v1.0** corpora. It supplements `Talezo_Specification_v1.0.md` / `Talezo_Specification_v1.0.pdf` and Decisions D25, D28, D41, D49, D59, D63, and D66-D71.

---

## 1. Style thresholds (`STYLE_RULES`)

The locked threshold table enforced by `evaluation/audit_suite.py` (`STYLE_RULES: dict`) is:

| Key | Value | Grounding | Meaning |
|---|---|---|---|
| `phrase_len_min` | `4` | Spec 2.5, D28 | Minimum target words per clause/phrase |
| `phrase_len_max` | `8` | Spec 2.5, D28 | Maximum target words per clause/phrase |
| `phrase_len_in_range_min_pct` | `70.0` | Spec 2.5, D28 | Minimum % of clauses whose word count is in `[4, 8]` |
| `shi_statement_min_pct` | `8.0` | Spec 6.3, 7 | Minimum % of statement utterances ending in conflict particle `shi` |
| `shi_statement_max_pct` | `16.0` | Target ~12% | Maximum % of statement utterances ending in conflict particle `shi` |
| `duplicate_rate_max_pct` | `0.5` | Corpus quality | Maximum % of exact duplicate utterances in a corpus |
| `unique_utterance_min_pct` | `90.0` | Corpus quality | Minimum % of unique utterances in a corpus |
| `pair_rate_min_pct` | `3.0` | Spec 8.5, 8.9, D25, D59 | Minimum % of utterances using a reliability pair or difrasismo |
| `pair_rate_max_pct` | `25.0` | D25 | Maximum % of utterances using a pair (pairs are a reliability/style tool, not the default) |
| `vocab_active_coverage_min_pct` | `70.0` | Lexicon coverage | Minimum % of the 497 `talezo_dictionary_v1_0_en.csv` roots used at least once |
| `max_single_particle_share_pct` | `60.0` | Spec 7 | Maximum share % of any single final particle among particle-bearing utterances |

### Release vs. small-corpus applicability

- **Full synthetic corpus releases** (such as `datasets/train_synthetic.jsonl`, >=1,000 utterances) MUST satisfy all 11 thresholds in `STYLE_RULES` simultaneously. These synthetic drill quotas balance particles (`ka <= 60%`) and oversample conflict `shi` (`8-16%`) so fine-tuned models see strong training coverage of every particle.
- **Curated organic corpora and live LoRA discourse** (such as `datasets/train_organic_curated.jsonl`) MUST satisfy 100.0% of all structural invariants (grammar, round-trip glossing, genderless-by-default, lexicon plausibility). In natural monologues, essays, and non-conflict dialogues, `ka` ("new to listener") may legitimately exceed 60% and `shi` ("memory conflict") naturally sits lower (~1-8%). Never inject artificial `da` or `shi` endings at the expense of epistemic accuracy. Post-LoRA organicness is audited against empirical multi-layer baselines in `evaluation/run_all_validators.py`.
- **Small synthetic test corpora** (~100-120+ varied utterances) can also satisfy all 11 thresholds when constructed across >=348 distinct `talezo_dictionary_v1_0_en.csv` roots (>=70% of 497). For focused micro-fixtures where vocabulary spread is intentionally narrow, callers inspect the targeted per-metric fields rather than requiring `vocab_active_coverage_min_pct >= 70.0`.

---

## 2. Exact metric definitions

All metrics in `compute_style_stats(utterances: list[str], lexicon: dict)` are computed deterministically over `utterances`:

1. **Phrase / clause length (`phrase_len_in_range_pct`, `phrase_len_mean`)**:
   - Strip trailing `.` from each utterance and split on `;` into clauses (ignoring empty whitespace segments; block-scoped `zuchema;` splits into its constituent period-terminated utterances first).
   - Each clause's word count is the number of whitespace-separated tokens in that clause (including its clause-final marker `gideshi`, `duhisha`, linker, or final particle, and `zuchema` if present in clause 0).
   - `phrase_len_mean` = arithmetic mean of clause word counts across all clauses (0.0 if empty).
   - `phrase_len_in_range_pct` = `100.0 * count(4 <= len(clause_words) <= 8) / total_clauses`.
   - Violates `phrase_len_in_range_min_pct` iff `phrase_len_in_range_pct < 70.0`.

2. **Conflict particle `shi` rate (`shi_statement_pct`)**:
   - Statement particles (Spec 7) are `{"ka", "da", "wa", "shi"}` (excludes questions `ma`, requests `ya`, interjections, and veiled speech).
   - `statement_count` = count of utterances whose validated `final_particle` is in `{"ka", "da", "wa", "shi"}`.
   - `shi_statement_pct` = `100.0 * count(final_particle == "shi") / statement_count` (0.0 if `statement_count == 0`).
   - Violates `shi_statement_min_pct` iff `shi_statement_pct < 8.0`.
   - Violates `shi_statement_max_pct` iff `shi_statement_pct > 16.0`.

3. **Repetition and uniqueness (`duplicate_rate_pct`, `unique_utterance_pct`)**:
   - Normalize each utterance via `u.strip()`.
   - Let `N = len(normalized)` and `U = len(set(normalized))`.
   - `unique_utterance_pct` = `100.0 * U / N` (0.0 if `N == 0`).
   - `duplicate_rate_pct` = `100.0 * (N - U) / N` (0.0 if `N == 0`).
   - Violates `duplicate_rate_max_pct` iff `duplicate_rate_pct > 0.5`.
   - Violates `unique_utterance_min_pct` iff `unique_utterance_pct < 90.0`.

4. **Particle mix (`particle_counts`, `max_single_particle_share_pct`)**:
   - Count `final_particle` across all utterances with a non-empty `final_particle` (`ka`, `da`, `wa`, `ma`, `ya`, `shi`).
   - Let `P = sum(particle_counts.values())`.
   - `max_single_particle_share_pct` = `100.0 * max(particle_counts.values()) / P` (0.0 if `P == 0`).
   - Violates `max_single_particle_share_pct` iff observed share `> 60.0`.

5. **Pairs and difrasismo rate (`pair_count`, `pair_rate_pct`)**:
   - Count utterances containing a comma-separated pair (that is, `"pair"` in `validator.validate_utterance(...)["constructions"]`, which excludes the repeated interjection `dariko, dariko.`).
   - `pair_rate_pct` = `100.0 * pair_count / N` (0.0 if `N == 0`).
   - Violates `pair_rate_min_pct` iff `pair_rate_pct < 3.0`.
   - Violates `pair_rate_max_pct` iff `pair_rate_pct > 25.0`.

6. **Vocabulary spread and Shannon entropy (`vocab_active_coverage_pct`, `vocab_entropy_bits`)**:
   - Collect all token roots `tok["root"]` (and clause markers) from validated clauses where `root in lexicon` (the 497-entry `language/talezo_dictionary_v1_0_en.csv`).
   - `vocab_active_used` = count of distinct `lexicon` roots observed.
   - `vocab_total` = `len(lexicon)` (497).
   - `vocab_active_coverage_pct` = `100.0 * vocab_active_used / vocab_total`.
   - `vocab_entropy_bits` = Shannon entropy `H = -sum(p_i * log2(p_i))` in bits over empirical token frequencies of observed `lexicon` roots (0.0 if no roots observed).
   - Violates `vocab_active_coverage_min_pct` iff `vocab_active_coverage_pct < 70.0`.

---

## 3. Structural invariants checked alongside style

A corpus release passes the full audit (`report_card["passed"] == True`) only when style rules pass **and** all five structural invariants reach **100.0%**:

### 3.1 Grammar validity (`evaluation/validator.py`)
- 100% of utterances pass `validator.validate_utterance(utterance, lexicon)`.

### 3.2 Lossless round-trip fidelity (`parse_to_gloss` and `gloss_to_text`)
- Every valid utterance maps deterministically to a Talezo v1.0 morphemic gloss via `parse_to_gloss(utterance, lexicon, allow_reserved=...)` and reconstructs identically (`reconstructed == utterance.strip()`) via `gloss_to_text(gloss, lexicon)`.
- Gloss tags (D49, D66-D70):
  - Roles: `ACT` (`ga`), `PT` (`pa`), `REC` (`ni`), `LOC` (`de`)
  - Sources: `CTX` (`ko`), `MEM` (`no`), `TLD` (`ki`), `WGT` (`ro`), `INF` (`ri`)
  - Particles: `NEW` (`ka`), `SHR` (`da`), `YRS` (`wa`), `Q` (`ma`), `REQ` (`ya`), `CNF` (`shi`)
  - Function / markers: `NOT` (`shoheme`), `COMPACT` (`zuchema`), `COMPACT_BLOCK` (`zuchema;`), `TOPIC` (`gideshi`), `QUOTE` (`duhisha`), `REL` (`dishega`), `CONF` (`bezira` / `muhoga` / `yobiwi`), `VEIL` (`redale`), `Z64` (`z64`), `CHK:` (`:`), and linkers (`AND`, `BUT`, `OR`, `BECAUSE`, `SO`, `THEN`, `IF`, `UNLESS`, `WHILE`, `ALTHOUGH`, `UNTIL`).
- `zuchema` compact utterances and `zuchema;` compact blocks preserve compact register in gloss and reconstruct losslessly.
- `redale` veiled utterances (Tier 1 syllable-shift and Tier 2 `z64` Base-64 CV) preserve `<name>ni redale; <ciphertext>.` losslessly.
- Invalid utterances raise `ValueError` in `parse_to_gloss` and return `ok=False` in `check_roundtrip`.
- Malformed or ungrammatical glosses raise `ValueError` in `gloss_to_text`.

### 3.3 Dialogue state-to-source consistency (D41 and Spec 6.3)
- `parse_dialogue_state_from_prompt(user_prompt)` parses structured prompts (`Context:`, `Memory:`, `Told:`, `Background:`, `Inferred:`, where `none` means empty).
- Canonical state dict schema:
  ```python
  {
      "context": list[str],
      "told": list[str],
      "memory": list[str],
      "background": list[str],
      "inferred": list[str],
      "has_explicit_background": bool,
      "has_explicit_inferred": bool,
  }
  ```
- **D41 source precedence:** When the same fact appears in multiple stores, the required verb source ending is the highest-precedence store present in strict order:
  `ko` (Context) > `ki` (Told) > `no` (Memory) > `ro` (Background) > `ri` (Inferred).
- **Spec 6.3 conflict rule:** When `context` and `memory` hold disagreeing values (or opposite negation polarity) for the same `(doer, predicate)` slot, and a statement asserts the `context` claim, the verb MUST carry `ko` and the utterance MUST end in particle `shi` (`expected_conflict=True`). Conversely, `shi` is forbidden when `context` and `memory` agree or only one holds the slot.
- Interjections (`dariko, dariko.`, `nomaki.`, `pakino.`, `shinopa.`) carry no source ending (`expected_source=""`, `expected_conflict=False`, `ok=True`).

### 3.4 Genderless-by-default compliance (D63, Spec 5.3)
- When `scenario_allows_gender=False` (default):
  - Talezo utterances MUST NOT contain any of the 6 `Sex and gender` roots from `talezo_dictionary_v1_0_en.csv`: `pugule`, `sezoche`, `muvipa`, `wizoni`, `lewochi`, `pumoya`.
  - Paired English text (when provided) MUST NOT contain unmarked gendered pronouns or gendered human nouns or titles (whole-word, case-insensitive: `he`, `him`, `his`, `himself`, `she`, `her`, `hers`, `herself`, `man`, `men`, `woman`, `women`, `male`, `female`, `boy`, `boys`, `girl`, `girls`, `mr`, `mrs`, `ms`, `sir`, `madam`, `father`, `mother`, `brother`, `sister`, `son`, `daughter`, `husband`, `wife`, `king`, `queen`, `gentleman`, `lady`, `ladies`).
  - Gender-neutral English terms such as `actor`, `human`, `person`, `self`, `participant`, `partner`, `they`, `them`, `their`, `someone` MUST NOT be falsely flagged.
- When `scenario_allows_gender=True`: sex/gender roots and gendered English terms are permitted (`ok=True`).

### 3.5 Lexicon `kind` / valency plausibility
- Validates every clause against `language/talezo_dictionary_v1_0_en.csv` `kind`, `doer`, and `acted_on`:
  - `.ga` (doer) head noun `kind` must belong to the verb's `|`-separated `doer` set (when non-empty).
  - `.pa` (acted on) head noun `kind` must belong to the verb's `|`-separated `acted_on` set (and a `V` with empty `acted_on` must not take a `.pa` argument).
  - **D36 possessor-before-head:** When two non-comma nominal tokens (`N`/`NV`/`NAME`) share the same role consecutively, only the final head noun is checked against valency (for example, `biletipa gowibapa` checks `gowiba`, not possessor `bileti`).
  - **Comma pairs:** Both nominals in a comma pair are heads and both must satisfy valency.
  - **Special nominals:** 2-syllable `NAME` has effective `kind == "PART"`; `zirulo` = `PART`; `weveyo` = `PLACE`; `chosheho` ("what") acts as a wildcard matching any non-empty `doer`/`acted_on`; standalone `NUMERAL` phrases have effective `kind == "ABSTRACT"`.
  - Interjections, `redale` veiled speech, `gideshi` topic prefixes, and `M_PRED` (`be_predicate`) clauses with empty `doer`/`acted_on` pass plausibility.

---

## 4. Return schemas for `evaluation/audit_suite.py`

- `check_roundtrip(utterance, lexicon, *, allow_reserved=None)` returns `{"ok": bool, "gloss": str, "reconstructed": str, "reason": str}`.
- `check_state_to_source(state, utterance, lexicon)` returns `{"ok": bool, "expected_source": str, "observed_sources": list[str], "expected_conflict": bool, "observed_conflict": bool, "reason": str}`.
- `check_genderless(utterance, lexicon, *, english_text=None, scenario_allows_gender=False)` returns `{"ok": bool, "flagged_conlang": list[str], "flagged_english": list[str], "reason": str}`.
- `check_plausibility(utterance, lexicon)` returns `{"ok": bool, "violations": list[str], "reason": str}`.
- `compute_style_stats(utterances, lexicon)` returns `{"ok": bool, "violations": list[str], "total_utterances": int, "unique_utterances": int, "duplicate_rate_pct": float, "unique_utterance_pct": float, "clause_count": int, "phrase_len_mean": float, "phrase_len_in_range_pct": float, "statement_count": int, "shi_statement_pct": float, "pair_count": int, "pair_rate_pct": float, "particle_counts": dict[str, int], "max_single_particle_share_pct": float, "evidential_counts": dict[str, int], "vocab_active_used": int, "vocab_total": int, "vocab_active_coverage_pct": float, "vocab_entropy_bits": float}`.
- `compute_diversity_metrics(utterances, lexicon)` returns `{"total_utterances": int, "evidential_entropy_bits": float, "non_ko_evidential_pct": float, "gideshi_topic_pct": float, "dishega_relative_pct": float, "confidence_marker_pct": float, "zuchema_compact_pct": float, "difrasismo_or_pair_pct": float, "hex_or_veiled_pct": float, "native_feature_density": float, "unique_parse_skeletons": int, "parse_skeleton_entropy_bits": float}`.
- `export_audit_sample(records, out_path, *, lexicon, n=50, seed=42)` returns `list[dict]`, writing `n` (or `len(records)` if smaller) deterministic JSONL rows, each containing `"utterance"`, `"english"`, `"gloss"`, `"validation"`, `"plausibility"`, `"gender"`, `"naturalness_1_5"`, `"fidelity_1_5"`, `"notes"`.
- `generate_report_card(corpus_source, lexicon, *, sample_limit=None, out_json=None, out_md=None, audit_sample_out=None)` returns `dict`, accepting `.jsonl`, `.zip`, or a directory containing `train_synthetic.jsonl` (or `train.jsonl`), returning `{"corpus_source", "total_records", "conlang_records", "dialogue_records", "invariants", "style", "diversity", "passed"}` and optionally writing JSON, Markdown, and audit-sample JSONL files.
