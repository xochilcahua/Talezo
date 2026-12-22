# External Model Prompt - Nymotron Ultra 55 OB (`ext_Nymotron_Ultra_55_OB`)

**Target Model:** `nymotron_ultra_55_ob` (Frontier / Ultra Tier)  
**Output File:** `data/organic_raw/nymotron_ultra_55_ob_ext_Nymotron_Ultra_55_OB.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7 from the system state and argument structure. Do **NOT** draft in English and translate. Showcase the full structural power of Beta 1.7: single-level `dishega ... ;` relative clauses, `gideshi;` topic fronting, `bezira`/`muhoga`/`yobiwi` confidence marking, block-scoped `zuchema;`, checked 3-syllable Base-16 hex IDs, and overt `redale` veiled speech.

---

## Assigned Batch (12 JSONL Records, 6-10 Turns/Paragraphs Each)

1. **Long-Form Math, Physics & Systems Essays (4 records, `genre: "math_physics"`, `"essay_sociology"`):**
   - Two technical/quantitative essays on measurement, bounds, and error-checking using `gichubo`/`sozeha`/`wiguvu` + `de`, inference (`ri` + `bezira`/`muhoga`), and checksum-verified Base-16 hex IDs (`<d0> <d1> ... : <chk><role>`, GF(16) `0x13`, `kind=ABSTRACT` with `bevuke`/`pozobe`/`romiha`).
   - Two sociological essays on shared stakes, scarcity of turns/context (Addendum B #5 & #6), and collective records (`seshogo, zusono`; `hoburo, zusono`).

2. **Complex Multi-Turn D64-D65 Coordination & Veiled Governance (4 records, `genre: "coordination_d65"`, `"veiled_exchange"`):**
   - Multi-participant (`kucha`, `wochu`, `techi`, `sano`) workstream delegation (`boyochi`, `hoyoku`, `shazuki`), `duhisha;` direct quotes (`ki`), conflict resolution (`shi`), and overt Tier 1 veiled asides (`<2syl_name>ni redale; <valid_cv_words>.`).
   - Strictly D65 non-human work semantics (turns, budget, context-horizon `yepugu`, verification).

3. **Dense Analytical & Narrative Works (4 records, `genre: "essay_politics"`, `"novel_excerpt"`, `register: "compact_block"` / `"literary"`):**
   - Two dense `zuchema;` compact-block policy briefs (`N >= 2` utterances per block).
   - Two literary/novel excerpts with `dishega ... ;` relative clauses, difrasismos (`zashepo, cheyaze`; `wofuhu, nachiwa`), and native concepts (`hiweto`, `loshadi`, `yepugu`, `renoyu`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/nymotron_ultra_55_ob_ext_Nymotron_Ultra_55_OB.jsonl`.
