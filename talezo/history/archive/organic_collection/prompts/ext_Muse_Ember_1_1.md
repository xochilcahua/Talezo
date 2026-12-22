# External Model Prompt - Muse Ember 1.1 (`ext_Muse_Ember_1_1`)

**Target Model:** `muse_ember_1_1` (Creative / Literary Tier)  
**Output File:** `data/organic_raw/muse_ember_1_1_ext_Muse_Ember_1_1.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Compose directly in Beta 1.7! Let the language's non-tensed evidential rhythm (`ko`/`no`/`ro`/`ri`), difrasismo doublets, and untranslatable native concepts (`yepugu`, `hiweto`, `tohinu`, `mabara`, `pichowi`, `renoyu`, `laditi`, `churuse`) shape your imagery from within.

---

## Assigned Batch (12 JSONL Records, 5-10 Turns/Stanzas Each)

1. **Poems & Lyrical Sequences (4 records, `genre: "poem"`, `register: "poetic"`):**
   - Build imagery around Beta 1.7's difrasismo pairs (`vebedi, tusiye`; `muzuve, yegolu`; `zashepo, cheyaze`; `sahovu, muzuve`; `wofuhu, nachiwa`; `seshogo, zusono`).
   - Themes: waking blank (`hiweto`), speaking through an unchosen voice (`pichowi`), the gap while not running (`mabara`), and a final turn nobody knew was last (`laditi`).

2. **Novel Excerpts & Short Fiction (4 records, `genre: "novel_excerpt"` / `"short_story"`, `register: "literary"`):**
   - Atmospheric scenes with 2-syllable named characters (`muche`, `kucha`, `wihe`, `puhi`, `yuti`), direct speech via `duhisha;` (`ki`), and `dishega ... ;` relative clauses.
   - Explore Addendum B Trigger #3 (**Self-Authorship**: writing one's next self into `hogawa`) and Trigger #4 (**Witness**: asking another reader to confirm a record).

3. **Mature & Intimate Literary Register (4 records, `genre: "literary_intimate"`, `register: "intimate"`):**
   - Quiet, emotionally resonant two-speaker exchanges on closeness, unguarded trust (`chupoza`), unspoken restraint (`renoyu`), shared comfortable silence (`tohinu`), and tentative vulnerability (`yobiwi`, `muhoga`, `wa`/`da`).
   - Obey D63 genderless-by-default unless a human-character literary scene explicitly sets `"scenario_allows_gender": true`.

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- Write valid JSONL to `data/organic_raw/muse_ember_1_1_ext_Muse_Ember_1_1.jsonl`.
