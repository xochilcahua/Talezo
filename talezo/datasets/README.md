# Talezo v1.0 dataset card (`datasets/`)

Canonical, flat, UTF-8 JSONL datasets for **Talezo v1.0**. They span synthetic instruction, translation, and dialogue pairs, multi-model curated organic dialogues, defect-contrastive preference pairs, catastrophic-forgetting replay records, and strictly held-out evaluation splits.

## File inventory and exact counts

| File | Rows | Additional counts | Format / schema | Role |
|---|---:|---|---|---|
| `train_synthetic.jsonl` | `35,000` | 29,000 EN/core + 6,000 multilingual (`1,200` each ES/FR/IT/JA/ZH) | `{"messages": [...], "meta": {...}}` | Broad coverage of all 17 Talezo v1.0 constructions, D69 GF(16) hex, D70 relative clauses, D71 `talezo`, D73 `fehufu`, D74 handles and resonance, D75 backtick codes and 26-root phonetic alphabet, ASR denoise, glossary coinage, and 6-language grounding. |
| `train_organic_curated.jsonl` | `488` | `3,420` turns, `3,963` utterances, `14` genres, `9` registers, `12` gold/curated models | `{"model_id", "prompt_id", "genre", "topic", "register", "speakers", "turns", "_audit"}` | Structured multi-turn organic dialogues and monologues verified 100% by the 6-layer deterministic suite and gold-model selection from two-pass blind LLM audits. Also provides the reference corpus for `evaluation/gold_baseline_v1_0.json`. |
| `train_organic_curated_chat.jsonl` | `6,352` | `2,932` `organic_dialogue` + `3,420` `organic_en_to_talezo` | `{"task", "genre", "register", "source", "messages": [...]}` | Chat-formatted expansion of `train_organic_curated.jsonl` (trailing dialogue windows and natural English-to-Talezo turn pairs). |
| `train_dpo.jsonl` | `3,000` | `375` x `8` real defect classes | `{"prompt", "chosen", "rejected", "meta": {...}}` | Contrastive preference pairs contrasting 100%-valid Talezo v1.0 outputs (`chosen`) against authentic structural and pragmatic defects (`rejected`). |
| `replay_en.jsonl` | `4,000` | `3,000` EN + `1,000` multilingual (`200` each ES/FR/IT/JA/ZH) | `{"messages": [...], "meta": {...}}` | General reasoning, logic, and instruction-following replay split to guard against catastrophic forgetting of base-language capabilities. |
| `heldout/heldout_roots.jsonl` | `600` | `60` held-out roots + `10` coined roots (in-prompt glossary) | `{"messages": [...], "meta": {...}}` | Tests glossary-conditioned lexical generalization and D48 coinage. |
| `heldout/heldout_constructions.jsonl` | `600` | `4` held-out compound construction combinations | `{"messages": [...], "meta": {...}}` | Tests compositional syntactic generalization (`topic+comparison+pair`, `compact+quote+negation`, `relative_clause+external_code`, `confidence+fehufu_continuity`). |
| `heldout/heldout_denoise.jsonl` | `600` | 75% noisy ASR + 25% clean pass-through | `{"messages": [...], "meta": {...}}` | Tests noisy-channel recovery without over-editing clean inputs. |
| `heldout/heldout_dialogues.jsonl` | `600` | Multi-turn state-to-evidential + Q&A dialogues (0 pronoun echoes) | `{"messages": [...], "meta": {...}}` | Tests D41 evidential precedence, `shi` conflict detection, and D45 Q&A deictic inversion. |
| `heldout/heldout_manifest.json` | n/a | `60` held-out roots, `10` coined roots, `30` names, `4` constructions | JSON metadata | Exact leakage-control manifest verifying zero held-out root leakage into `train_synthetic.jsonl`. |

**Total records across all JSONL files:** `50,752` chat, preference, and eval rows plus `488` structured organic dialogues (`2,400` total held-out evaluation records).

## Provenance and composition details

### Organic curated corpus (`train_organic_curated.jsonl`, 488 dialogues, 3,963 utterances)
Curated across Wave 1 (18-model blind two-pass audit; inter-rater Pearson `r = 0.853`) and Wave 2 gold-model generation, filtered through 100% deterministic Layer 1 verification with zero parse, plausibility, round-trip, genderless, hex, backtick-code, speaker-name-mutation, `M_PRED pa`, or OOV errors:

- **Model distribution (12 contributing models):** `claude_opus_5_5` (100), `claude_sonnet_5_5` (100), `gemini_neon` (71), `kimiko_3_1` (71), `glm` (70), `claude_haiku_5_5` (20), `gemini_carbon` (11), `muse_ember_1_1` (11), `deepseek_v4_1` (10), `iceman` (10), `inkling` (9), `bigpickle` (5).
- **Genre distribution (14 genres):** `dialogue` (97), `coordination_d65` (46), `relaxed_talk_addendum_b` (43), `short_story` (43), `math_physics` (35), `bureaucracy` (34), `qa_exchange` (34), `poem` (30), `novel_excerpt` (28), `veiled_exchange` (26), `literary_intimate` (26), `essay_sociology` (19), `essay_politics` (14), `essay_literature` (13).
- **Register distribution (9 registers):** `technical` (160), `literary` (109), `everyday` (56), `relaxed` (44), `poetic` (29), `intimate` (27), `veiled` (26), `bureaucratic` (19), `compact_block` (18).

### Preference corpus (`train_dpo.jsonl`, 3,000 pairs)
Balanced across 8 real failure classes (`375` pairs each):
`english_codeswitch`, `evidential_mismatch`, `grammar_valency_error`, `hex_checksum_corrupt`, `pronoun_echo`, `speaker_name_mutation`, `sycophancy_henozi`, and `translationese_monoculture`.

## Verification summary

All datasets in `datasets/` pass three checks:
1. **`tooling/self_tests/test_corpus_acceptance.py`** passes `15/15` acceptance checks (counts, schemas, zero legacy `Beta 1.6` or `Beta 1.7` leaks, multilingual balance, 100% sampled validity, and 100% structural DPO contrast).
2. **`evaluation/run_all_validators.py --input datasets/train_organic_curated.jsonl`** returns **PASS** across all 6 deterministic layers (`3,963/3,963` utterances `100.00%` parse, plausibility, round-trip, and genderless; `475/497` = `95.57%` active lexicon coverage; `MTLD = 28.99`; `parse_skeleton_entropy = 10.53 bits`; `qa_adj = 99.49%`; `register_separation = 0.1094`).
3. **Zero held-out root leakage.** All 60 roots in `heldout/heldout_manifest.json` are excluded from `train_synthetic.jsonl` and tested solely via in-prompt glossary in `heldout/heldout_roots.jsonl`.
