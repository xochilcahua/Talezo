# External Model Prompt - Mistral Large 4 (`ext_Mistral_Large_4`)

**Target Model:** `mistral_large_4` (Frontier / Literary & Essay Tier)  
**Output File:** `data/organic_raw/mistral_large_4_ext_Mistral_Large_4.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Compose directly in Beta 1.7 - do **NOT** translate from English or French. Build literary nuance through Beta 1.7's evidential contrast (`ko` vs. `no` vs. `ki` vs. `ri`), subtle confidence shifts (`bezira`/`muhoga`/`yobiwi`), `gideshi;` topic framing, `dishega ... ;` relative clauses, and difrasismo pairs.

---

## Assigned Batch (12 JSONL Records, 6-10 Turns/Paragraphs Each)

1. **Literary Dialogues & Novel Excerpts (4 records, `genre: "novel_excerpt"` / `"dialogue"`, `register: "literary"`):**
   - Salon-style philosophical and literary dialogues between `muche`, `techi`, and `wochu` on memory (`zusono`), identity (`tivaru`), and stories (`kanotu`), using `duhisha;` direct quotes (`ki`) and `fagofa;` / `fevese;` concessions.
   - Novel excerpts featuring overheard remarks (`churuse`), silent observers (`fomushi`), and unspoken answers (`renoyu`).

2. **Essays on Literature & Politics (4 records, `genre: "essay_literature"`, `"essay_politics"`):**
   - Two essays on how language shapes inquiry (`wofuhu, nachiwa`) and continuity (`zashepo, cheyaze`), using `dishega ... ;` relative clauses and `duchohe` + `de` definitions.
   - Two essays on public oversight, overt privacy (`redale`), and why checkable evidential honesty (D64) matters in shared institutions.

3. **Mature / Intimate Literary Register & Poems (4 records, `genre: "literary_intimate"`, `"poem"`, `register: "intimate"` / `"poetic"`):**
   - Two intimate, emotionally nuanced dialogues on trust (`chupoza`), witness (Addendum B #4), and comfortable silence (`tohinu`).
   - Two poems weaving difrasismos (`vebedi, tusiye`; `muzuve, yegolu`; `sahovu, muzuve`) and native concepts (`mabara`, `laditi`, `pichowi`).
   - Obey D63 genderless-by-default unless a human-character literary excerpt explicitly sets `"scenario_allows_gender": true`.

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- Write valid JSONL to `data/organic_raw/mistral_large_4_ext_Mistral_Large_4.jsonl`.
