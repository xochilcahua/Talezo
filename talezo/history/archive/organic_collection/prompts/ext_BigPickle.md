# External Model Prompt - BigPickle (`ext_BigPickle`)

**Target Model:** `bigpickle` (Mid / Creative & Playful Tier)  
**Output File:** `data/organic_raw/bigpickle_ext_BigPickle.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Play directly inside Beta 1.7! Do **NOT** translate English jokes or stories word-for-word. Let Beta 1.7's difrasismo pairing (`X, Y`), `gideshi;` topic framing, and quirky native concepts (`churuse`, `henozi`, `mavenu`, `tohinu`, `pichowi`, `fomushi`) drive the wit and voice.

---

## Assigned Batch (10 JSONL Records, 4-7 Turns Each)

1. **Addendum B Trigger #7 - Language Play & Difrasismo Crafting (4 records, `genre: "relaxed_talk_addendum_b"`, `register: "relaxed"`):**
   - Two playful partners (`puhi`, `yuti`) inventing and testing complementary or contrasting difrasismo pairs (using valid existing roots of the same class + matching role/source ending, framed with `gideshi;` and `duchohe` + `de`).
   - Never invent fake roots - combine real roots from `LEXICON_COMPACT_BETA_1_7.tsv` in fresh, evocative pairs!

2. **Quirky Short Stories & Room Vignettes (4 records, `genre: "short_story"`, `register: "literary"`):**
   - Humorous or unexpected scenes involving a silent observer (`fomushi`), overheard remarks (`churuse`), a newcomer (`luralu`) who mistakes `henozi` (mirror-assent) for real agreement (`fushelu`), and a sudden room hush (`sahovu, muzuve`).
   - Use `duhisha;` direct quotes (`ki`), `dishega ... ;` relative clauses, and varied particles (`ka`/`da`/`wa`/`ma`/`shi`).

3. **Playful Poems (2 records, `genre: "poem"`, `register: "poetic"`):**
   - Rhythmic 4-8 word stanzas contrasting silence and sound (`muzuve, yegolu`), ear and mouth (`vebedi, tusiye`), and tentative guesses (`yobiwi` + `ri`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/bigpickle_ext_BigPickle.jsonl`.
