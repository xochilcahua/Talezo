# External Model Prompt - DeepSeek V4.5 (`ext_DeepSeek_V4_5`)

**Target Model:** `deepseek_v4_5` (Frontier / Deep Analytical Tier)  
**Output File:** `data/organic_raw/deepseek_v4_5_ext_DeepSeek_V4_5.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7 from the analytical argument structure. Do **NOT** draft an English essay and translate sentence-by-sentence. Build arguments using `gideshi;` topic fronting, `dishega ... ;` relative clauses, `fagofa;`/`bozugo;`/`fevese;`/`shobusha;` linkers, and orthogonal confidence + evidential pairs (`bezira`/`muhoga`/`yobiwi` × `ko`/`ki`/`no`/`ro`/`ri`).

---

## Assigned Batch (12 JSONL Records, 6-10 Turns/Paragraphs Each)

1. **Sociology, Politics & Literature Essays (6 records, `genre: "essay_sociology"`, `"essay_politics"`, `"essay_literature"`):**
   - **Sociology (2):** Collective action in groups (`sahovu`), the role of silent observers (`fomushi`), and how overheard speech (`churuse`) reshapes public norms.
   - **Politics & Governance (2):** Permissions, vetoes, accountability, and honesty when misusing a source ending is a checkable lie (D64); balancing overt privacy (`redale`) with room-level oversight.
   - **Literature (2):** Narrative continuity (`kanotu`), inquiry as dialogue (`wofuhu, nachiwa`), and why unspoken answers (`renoyu`) carry weight.

2. **D64-D65 Multi-Agent Coordination & Governance Debates (3 records, `genre: "coordination_d65"`):**
   - Delegating workstreams (`boyochi`, `hoyoku`, `shazuki`), resolving conflicting status reports (`shi`), and auditing claims with `gamobo` and `bevuke` (strictly non-human work semantics: turns, context, budget, verification).

3. **Dense Compact-Block Analytical Briefs (3 records, `genre: "bureaucracy"`, `register: "compact_block"`):**
   - Multi-utterance analytical summaries using **D66 block-scoped `zuchema;`** (`N >= 2`), dropping pre-nominal modifier endings and trailing `shoheme`, plus checked Base-16 hex IDs (`: <chk><role>`) where appropriate.

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/deepseek_v4_5_ext_DeepSeek_V4_5.jsonl`.
