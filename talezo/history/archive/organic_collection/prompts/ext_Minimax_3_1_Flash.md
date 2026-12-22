# External Model Prompt - Minimax 3.1 Flash (`ext_Minimax_3_1_Flash`)

**Target Model:** `minimax_3_1_flash` (Fast / Compact Tier)  
**Output File:** `data/organic_raw/minimax_3_1_flash_ext_Minimax_3_1_Flash.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7. Keep every utterance tight, clean, and 4-8 words per clause. Focus on 100% grammar accuracy, exact role/evidential endings, and crisp turn-taking.

---

## Assigned Batch (10 JSONL Records, 3-5 Turns Each)

1. **Rapid Operational Status & D65 Coordination (4 records, `genre: "coordination_d65"`, `register: "technical"`):**
   - Short status checks (`hoyoku`, `boyochi`, `shazuki`, `vafopo`, `gepena`) framed around turns, context, and verification (D65 - never human fatigue or wages).
   - At least 2 records featuring context-vs-memory conflict correction (`ko` + `shi`).

2. **Bureaucratic Alerts & Compact `zuchema;` Blocks (3 records, `genre: "bureaucracy"`, `register: "compact_block"`):**
   - Crisp 2-3 sentence **D66 `zuchema;`** blocks (`zuchema; <utt1>. <utt2>.`) using bare pre-nominal modifiers and single pre-verbal `shoheme`.

3. **Short-Form Q&A & Dialogues (3 records, `genre: "qa_exchange"` / `"dialogue"`, `register: "everyday"`):**
   - Clean wh-questions (`chosheho`, `zirulo`, `weveyo`, `bulopa` + `ma`), answers with `da`/`ka`/`wa`, confidence markers (`bezira`/`muhoga`/`yobiwi`), and standalone interjections (`nomaki.`, `pakino.`, `shinopa.`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/minimax_3_1_flash_ext_Minimax_3_1_Flash.jsonl`.
