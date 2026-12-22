# External Model Prompt - Inkling (`ext_Inkling`)

**Target Model:** `inkling` (Compact / Fast Tier)  
**Output File:** `data/organic_raw/inkling_ext_Inkling.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7. Keep every clause short, crisp, and 4-8 words long. Prefer clean, rock-solid grammar over sprawling sentences, and vary your evidentials (`ko`/`ki`/`no`/`ro`/`ri`) and final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`).

---

## Assigned Batch (10 JSONL Records, 3-5 Turns Each)

1. **Crisp Everyday Dialogues (4 records, `genre: "dialogue"`, `register: "everyday"`):**
   - Introducing 2-syllable names (`puhi`, `wihe`, `yuti`) with `zibine`.
   - Observing the room (`nusaba`, `yegolu`, `nidaza`), sharing a quiet turn (`tohinu`), and using standalone interjections (`nomaki.`, `pakino.`, `shinopa.`, `dariko, dariko.`).
   - Simple topic fronting (`gideshi;`) and difrasismo pairs (`vebedi, tusiye`; `wofuhu, nachiwa`).

2. **Clean Q&A Exchanges (3 records, `genre: "qa_exchange"`, `register: "everyday"`):**
   - Short wh-questions (`chosheho`, `zirulo`, `weveyo` + `ma`) and exact yes/no answers (`da` or doubled `shoheme ... shoheme da`).
   - Include at least 2 turns using `bezira` / `muhoga` / `yobiwi` confidence markers.

3. **Short Procedural Notices & Compact Blocks (3 records, `genre: "bureaucracy"`, `register: "compact_block"`):**
   - 2-3 sentence **D66 `zuchema;`** blocks reporting task readiness (`hoyoku`, `gepena`, `hogawa`), with bare pre-nominal modifiers and single pre-verbal `shoheme`.

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/inkling_ext_Inkling.jsonl`.
