# Gemini Hydrogen Pilot Prompt - Fast / Compact Tier (`pilot_gemini_hydrogen`)

**Target Model:** `gemini_hydrogen` (Fast / Compact Tier)  
**Output File:** `data/organic_raw/gemini_hydrogen_pilot_gemini_hydrogen.jsonl`  
**Required Reference Files (read in full before writing):**
1. `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
2. `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
3. `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Mandate: Think Directly in Beta 1.7

Do **NOT** draft in English and translate word-for-word. Start from the epistemic state (`ko` direct, `ki` told, `no` remembered, `ro` background, `ri` inferred) and compose crisp, natural 4-8 word Beta 1.7 clauses directly.

---

## Assigned Corpus Batch (12 JSONL Records, 3-6 Turns Each)

Keep every utterance clean, concise, and 100% compliant with `validator_v1_7.py` and `dictionary_v2_beta17.csv` valency (`doer` / `acted_on`):

1. **Crisp Everyday Dialogues (4 records, `genre: "dialogue"`):**
   - Greeting & introducing a newcomer (`luralu`, `zibine`, 2-syllable names like `muche`, `puhi`, `wihe`).
   - Quick room check: hearing a sound (`yegolu`, `nidaza`), asking what happened (`chosheho` + `ma`), answering with `da`/`ka`.
   - Catching a context-vs-memory discrepancy (`ko` + `shi`) and resolving it cleanly.
   - Handing off the speaking turn (`wa`), using standalone interjections (`nomaki.`, `pakino.`, `shinopa.`, `dariko, dariko.`).

2. **Bureaucratic Notices & Procedural Checklists (4 records, `genre: "bureaucracy"`):**
   - Room session opening & record-keeping protocol (`hogawa`, `shehole`, `gepena`).
   - Compact operational log using **D66 block-scoped `zuchema;`** (`zuchema; <utt1>. <utt2>. <utt3>.`) with bare pre-nominal modifiers and single pre-verbal `shoheme`.
   - Verification checklist using **D67 confidence markers** (`bezira`, `muhoga`, `yobiwi`) paired with `ko`/`ki`/`ri`.
   - Task delegation notice (`boyochi`, `hoyoku`, `shazuki`) framed around turns, context, and verification (D65 - never human fatigue or pay).

3. **Clean Q&A Exchanges (4 records, `genre: "qa_exchange"`):**
   - Wh-questions with `chosheho` (what), `zirulo` (who), `weveyo` (where), `bulopa` (why), `futuva` (how) - always ending in `ma`.
   - Direct yes/no answers repeating the clause with `da` or doubled `shoheme ... shoheme da`.
   - One exchange with a direct quote (`duhisha;` + `ki` reporting verb).
   - One exchange with a single-level relative clause (`dishega ... ;`).

---

## Checklist Before Saving
- Lowercase ASCII only in `text`; valid punctuation `,` `;` `.` `:` only; every sentence ends with `.`.
- Every `V`/`NV`/`M_PRED` has an evidential ending (`ko/ki/no/ro/ri`); every `N`/`M`/`NV`/`NAME` has a role ending (`ga/pa/ni/de`) except bare `M` inside `zuchema`.
- Genderless-by-default (D63) in both `text` and `free_english`.
- Write strictly valid JSONL (one JSON object per line) to `data/organic_raw/gemini_hydrogen_pilot_gemini_hydrogen.jsonl`.
