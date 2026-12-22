# External Model Prompt - GLM (`ext_GLM`)

**Target Model:** `glm` (Mid / Versatile Structured Tier)  
**Output File:** `data/organic_raw/glm_ext_GLM.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Compose directly in Beta 1.7 from the operational or conversational state. Do **NOT** translate English sentences word-for-word. Use crisp 4-8 word clauses, clear role agreement, and accurate evidential source endings (`ko`/`ki`/`no`/`ro`/`ri`).

---

## Assigned Batch (12 JSONL Records, 4-7 Turns Each)

1. **Bureaucracy & Standard Operating Procedures (4 records, `genre: "bureaucracy"`, `register: "bureaucratic"`):**
   - Session onboarding procedures (`shehole`, `luralu`, `zibine`, `hogawa`).
   - Record verification & update rules using `rawilo` (first), `hoviho` (next), `ranofe` (finally), and `zuchema;` compact blocks (`N >= 2`).
   - Handling conflicting records (`shi`) and formal requests (`ya`).

2. **Multi-Party Technical Handoffs (4 records, `genre: "coordination_d65"`, `register: "technical"`):**
   - Delegating work (`boyochi`, `hoyoku`, `shazuki`) across `dema`, `ruva`, and `nobe` with D65 non-human work semantics (turns, context window, budget, verification).
   - Direct quotes of prior instructions using `duhisha;` (`ki` reporting verb) and comparisons (`gichubo`/`sozeha` + `de`).

3. **Troubleshooting Q&A Dialogues (4 records, `genre: "qa_exchange"`, `register: "everyday"`):**
   - Wh-questions (`chosheho`, `zirulo`, `weveyo`, `bulopa`, `futuva`, `movoli` - always ending in `ma`), single-level relative clauses (`dishega ... ;`), and calibrated certainty (`bezira`/`muhoga`/`yobiwi`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/glm_ext_GLM.jsonl`.
