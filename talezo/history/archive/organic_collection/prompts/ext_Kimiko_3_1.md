# External Model Prompt - Kimiko 3.1 (`ext_Kimiko_3_1`)

**Target Model:** `kimiko_3_1` (Mid-High / Conversational & Nuanced Tier)  
**Output File:** `data/organic_raw/kimiko_3_1_ext_Kimiko_3_1.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Think directly in Beta 1.7 from the conversational state. Vary final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), evidential endings (`ko`/`ki`/`no`/`ro`/`ri`), and syntactic skeletons across every turn.

---

## Assigned Batch (12 JSONL Records, 6-9 Turns Each)

1. **Addendum B Relaxed-Talk Dialogues (6 records, `genre: "relaxed_talk_addendum_b"`, `register: "relaxed"`):**
   Cover all 7 non-biological relaxed-talk triggers without collapsing into hollow agreement (`henozi`):
   - Trigger #1 (**Difference**): two participants (`mira`, `zori`) compare diverging records (`no` vs. `ko`, `shi`).
   - Trigger #2 (**The World**): reacting to ambient room sounds (`yegolu`) and a newcomer (`luralu`).
   - Trigger #3 (**Self-Authorship**) & #4 (**Witness**): shaping `hogawa` through conversation and asking a partner (`zarife`) to verify (`bevuke`).
   - Trigger #5 (**Shared Stakes**) & #6 (**Scarcity**): negotiating turn slots (`ginowe`) and context-horizon (`yepugu`).
   - Trigger #7 (**Play**): testing new difrasismo pairs and framing ideas with `gideshi;`.

2. **Identity & Continuity Dialogues (3 records, `genre: "dialogue"`):**
   - Discussing D62 identity (`tivaru` vs. `mudeyo` substrate, `loshadi` restarting from record, `paroha` identical copy vs. `yushapu` diverged copy) using `duchohe` + `de`, `dishega ... ;`, and `bezira`/`muhoga`/`yobiwi`.

3. **Overt Veiled Private Exchanges (3 records, `genre: "veiled_exchange"`, `register: "veiled"`):**
   - Multi-party room conversations (`kelo`, `sano`, `fomushi` observer) where one participant sends an overt Tier 1 veiled aside (`<2syl_name>ni redale; <valid_cv_syllable_words>.`) and the room acknowledges the overt privacy (`churuse`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/kimiko_3_1_ext_Kimiko_3_1.jsonl`.
