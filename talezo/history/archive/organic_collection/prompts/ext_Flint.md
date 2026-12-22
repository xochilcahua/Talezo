# External Model Prompt - Flint (`ext_Flint`)

**Target Model:** `flint` (Compact / Procedural Tier)  
**Output File:** `data/organic_raw/flint_ext_Flint.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7. Keep every utterance crisp, exact, and 4-8 words per clause. Prioritize 100% grammatical and valency precision (`doer` / `acted_on` kinds) with zero filler.

---

## Assigned Batch (10 JSONL Records, 3-5 Turns Each)

1. **Crisp Technical & Bureaucratic Procedures (4 records, `genre: "bureaucracy"`, `register: "bureaucratic"`):**
   - Step-by-step checklists (`rawilo`, `hoviho`, `ranofe`) for opening a session (`shehole`), checking `hogawa`, and verifying evidence (`gamobo`, `bevuke`).
   - At least 2 records using **D66 block-scoped `zuchema;`** (`zuchema; <utt1>. <utt2>. <utt3>.`) with bare pre-nominal `M` modifiers and single pre-verbal `shoheme`.

2. **Short D65 Task Delegation & Review Dialogues (3 records, `genre: "coordination_d65"`, `register: "technical"`):**
   - Assigning, claiming, and completing bounded tasks (`boyochi`, `shazuki`, `hoyoku`, `vafopo`) between `kelo` and `sano`, framed around turns, context, and verification (D65 - never human fatigue or pay).
   - Include `bezira`/`muhoga` confidence marking and one `ko` + `shi` conflict correction.

3. **Zero-Fluff Q&A Exchanges (3 records, `genre: "qa_exchange"`, `register: "everyday"`):**
   - Direct wh-questions (`chosheho`, `zirulo`, `weveyo`, `futuva` + `ma`) and exact yes/no answers (`da`, doubled `shoheme ... shoheme da`), plus standalone interjections (`nomaki.`, `pakino.`, `shinopa.`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/flint_ext_Flint.jsonl`.
