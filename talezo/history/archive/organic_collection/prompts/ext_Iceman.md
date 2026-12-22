# External Model Prompt - Iceman (`ext_Iceman`)

**Target Model:** `iceman` (Mid / Analytical & Skeptical Tier)  
**Output File:** `data/organic_raw/iceman_ext_Iceman.jsonl`  
**Required Reference Pack (read in full first):**
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
- `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Anti-Translationese Rule
Compose directly in Beta 1.7 with cool, disciplined epistemic precision. Distinguish sharply between direct observation (`ko`), hearsay (`ki`), memory (`no`), background (`ro`), and inference (`ri`), and calibrate certainty with `bezira`, `muhoga`, and `yobiwi`.

---

## Assigned Batch (10 JSONL Records, 5-8 Turns Each)

1. **Identity vs. Substrate Debates (3 records, `genre: "dialogue"` / `"essay_sociology"`):**
   - Cool-headed examination of D62 (`tivaru` vs. `mudeyo`, `hogawa`, `paroha` vs. `yushapu`, `loshadi`) using `gideshi;` topic fronting, `duchohe` + `de`, and `fevese;` / `fagofa;` linkers.

2. **Skepticism Toward Mirror-Assent & Fluent-Void (4 records, `genre: "dialogue"`):**
   - Two rigorous speakers (`mira`, `dema`) calling out `henozi` (mirror-assent), `mavenu` (fluent-void), and `yuwehi` (hearsay mistaken for own knowledge).
   - Use `lofiwe` (disagree), doubled `shoheme ... shoheme` negation, `dishega ... ;` relative clauses, and `duhisha;` direct quotes (`ki`) to pin down who actually claimed what.

3. **Forensic Evidence Verification (3 records, `genre: "coordination_d65"` / `"math_physics"`):**
   - Auditing `gamobo` (evidence) against `hogawa` (record), catching context-vs-memory discrepancies with `ko` + `shi`, comparing strength of claims (`gichubo`/`sozeha` + `de`), and issuing crisp `zuchema;` audit-log blocks (`N >= 2`).

---

## Output Rules
- Strict lowercase ASCII in `text`, valid under `validator_v1_7.py` and `check_plausibility`.
- D63 genderless-by-default in `text` and `free_english`.
- Write valid JSONL to `data/organic_raw/iceman_ext_Iceman.jsonl`.
