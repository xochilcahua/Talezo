# External Model Prompt - Step 5 Preview (`ext_Step5Preview`)

**Target Model:** `step5_preview` (Frontier / Reasoning Tier)  
**Output File:** `data/organic_raw/step5_preview_ext_Step5Preview.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7 from the logical and epistemic state. Do **NOT** draft in English and translate word-for-word. Leverage Beta 1.7's separation of evidential source (`ko`/`ki`/`no`/`ro`/`ri`) and confidence (`bezira`/`muhoga`/`yobiwi`).

---

## Assigned Batch (12 JSONL Records, 5-9 Turns/Paragraphs Each)

1. **Math & Physics Reasoning (5 records, `genre: "math_physics"`):**
   - Step-by-step formal derivations using ordering adverbs (`rawilo`, `hoviho`, `ranofe`), causal/conditional linkers (`bozugo;`, `shobusha;`, `hotobo;` - condition second!), and `bezira`/`muhoga` + `ri` (inferred).
   - Quantitative comparisons (`gichubo`/`sozeha`/`wiguvu`/`shewahu` + `de` standard).
   - At least 2 records featuring checksum-verified 3-syllable Base-16 hex values (`<d0> <d1> ... : <chk><role>`, GF(16) `0x13`, `kind=ABSTRACT` with `bevuke`/`pozobe`/`romiha`, e.g., `zofave chuhuku hufoha tiwipu : rovotepa` = `0x1A3F`).

2. **Formal Verification & Evidence Debates (4 records, `genre: "dialogue"`):**
   - Two analysts (`wochu`, `techi`) auditing a claim where current observation (`ko`) contradicts stored memory (`no`), using `shi` conflict marking, `dishega ... ;` relative clauses, and `duhisha;` direct quotes (`ki`).
   - Exposing `mavenu` (fluent-void) vs. verified `gamobo` (evidence).

3. **Compact Analytical Logs (3 records, `genre: "bureaucracy"` / `"coordination_d65"`):**
   - Multi-sentence technical verification blocks using **D66 block-scoped `zuchema;`** (`N >= 2`), bare pre-nominal modifiers, and single pre-verbal `shoheme`.

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/step5_preview_ext_Step5Preview.jsonl`.
