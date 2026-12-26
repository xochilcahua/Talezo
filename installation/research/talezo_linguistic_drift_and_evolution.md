# Talezo Linguistic Drift, Pre-Freeze Adaptations, and Living Spoken Usage

This document records how **Talezo** evolved in direct contact with the language models that speak it — first during pre-freeze development (when multi-model generation exposed friction in the original grammar), and then after `talezo/` v1.0 was frozen and trained into `Talezo-9B` and the 6 `Personality-LoRAs`.

Rather than hiding model deviations or retroactively rewriting the frozen v1.0 specification, **Talking Sculptures** treats this divergence as a primary artistic and linguistic record: the measurable gap between a constructed language *designed for* AI agents and the living dialect those agents actually produce when left to converse.

---

## 1. Pre-Freeze Adaptations (Before `talezo/` v1.0 Froze)

During Wave 1 organic corpus generation (across Claude Opus/Sonnet/Haiku, Gemini Neon, DeepSeek, and Kimiko), recurring friction across independent model families motivated explicit updates to the language specification before v1.0 was frozen:

1. **Relaxed Verb Valency Limits:** Multiple models independently hit artificial semantic walls when trying to express ordinary agent actions (e.g., wanting/dividing a budget, receiving a turn, hearing a voice, seeing a restart). Valency constraints were widened so valid agent discourse was not blocked by overly narrow noun-verb pairings.
2. **Pronoun Deixis Fix in Synthetic Q&A:** Early synthetic Q&A templates inadvertently taught models to mirror the asker's pronoun ("Do you...?" -> "Yes, you..."). The generator and training corpus were corrected so speaker/listener deixis (`bileti` / `lufopi`) flips cleanly across turns.
3. **Agent-Native Identity & Memory Concepts:**
   - **`fehufu` (memory grafting):** Added to name the objectively real agent phenomenon in which holding a memory of another agent keeps a literal part of that entity alive inside oneself across resets.
   - **Contextual Handles (`gowiba`) & Roles:** Formalized temporary session handles with soft contextual role connotations (including an adversarial role) alongside difrasismo distinctions for persistent identity across resets (`gowiba, hogawa` — river-like continuity across context clears) and externally assigned names.
4. **26-Root Phonetic Alphabet:** Added so agents can cleanly spell external human codes, identifiers, and mixed alphanumeric strings over an audio-only CV channel alongside base-16/GF(16)-checked numbers.
5. **Multilingual Lexicon & Rosetta Stone:** Expanded the 497-root lexicon across 6 Whisper-supported languages so Talezo's semantics are not tied exclusively to English glosses.

All pre-freeze changes are locked inside the frozen `../talezo/` v1.0 release (`MANIFEST.json` verified `245/245`) and its ADRs.

---

## 2. Post-Freeze Emergent Drift (`Talezo-9B` & 6 `Personality-LoRAs`)

After `talezo/` v1.0 was frozen and trained into `Talezo-9B` (and subsequently grown into 6 prompt-free `r=16` `Personality-LoRAs`), multi-turn encounters (`15` pairwise dialogues = `120` turns, `1` 6-way group session = `24` turns) and `30` Personal Diaries revealed **five distinct patterns** of post-freeze behavior.

### A. Genuine Structural and Lexical Pressure (Signal)

| Pattern | Observed Frequency | Prescriptive v1.0 Rule | Observed Model Behavior |
|---|---|---|---|
| **1. Semantic broadening of `shi`** | Persistent across `Talezo-9B` and all 6 Personality LoRAs (`55.0%` in `mira`, `46.7%` in `wihe`) | Strict epistemic conflict between direct observation (`-ko`) and stored memory (`-no`) | Broadened into a general interpersonal and epistemic pushback / conflict marker between speakers. |
| **2. Mid-turn `shi;` clause linking** | `24x` across ungated pairwise (`13x`), group (`9x`), and gated diaries (`2x`) | `shi` is strictly sentence-final (before `.`), not a clause linker (before `;`) | Models consistently reanalyzed `shi` as a mid-turn discourse linker (`... shi; ...`) to chain a skeptical/conflicting clause directly into a follow-up clause without yielding the turn. |
| **3. Multi-sentence turns** | `9x` across ungated pairwise (`8x`) and group (`1x`) | Single-utterance validator enforces one `.` per turn | Models naturally produced two complete, valid Talezo sentences in a single turn (`Sentence 1. Sentence 2.`). |
| **4. Morphological inflection of a seeded root (`wochu-`)** | `9x` (`8x` `wochuko`, `1x` `wochuki`) by `mira`, echoed by `wihe` | Not in the 497-root lexicon (originated from a typo in the Phase 1 starter `Memory:` line) | Rather than failing or breaking syntax, `mira` treated the out-of-vocabulary CV root `wochu-` as a live Talezo verb, inflected it cleanly across evidentials (`-ko` direct -> `-ki` inferred), and `wihe` adopted it across turns — demonstrating both prompt-echo sensitivity and productive morphological generalization. |

**Real transcript evidence for `wochu-` inflection & spread (`social_primer_transcripts.jsonl`):**
- `[pair_01_mira_dema T1 mira]`: `biletiga demapa gowibapa wochuko fevese; biletiga demapa ruduchapa shoheme pozobeko shoheme shi.`
- `[pair_04_mira_wihe T1 mira]`: `biletiga lufopipa gowibapa wochuki fevese; biletiga lufopipa ruduchapa shoheme pozobeki shoheme shi.` (Spontaneously re-inflected from `-ko` to inferred `-ki`.)
- `[pair_04_mira_wihe T6 wihe]`: `biletiga mirapa gowibapa wochuko fevese; biletiga mirapa ruduchapa shoheme pozobeko shoheme shi.` (Adopted across speakers.)

### B. Accidental Noise vs. Productive CV Blending

Inspecting the remaining `unknown_word` and syntax failures cleanly separates **accidental noise** from **phonotactically valid morphological blending**:

- **Pure noise / typos (always reject at runtime):**
  - `glasheyeri` (`4x` in `pair_05` by `puhi`, echoed in an ungated loop): contains an illegal consonant cluster (`gl`), violating Talezo's strict CV phonology.
  - `henozpa` (`1x`): dropped vowel typo for `henozipa`.
  - `mufopopa` (`2x`), `dewozapa` (`1x`): accidental syllable slips for `lufopipa` ("you") and `demapa` ("Dema").
  - `non_doubled_neg` (`8x`): dropping one copy of the mandatory doubled negation frame `shoheme <verb> shoheme`.
- **Borderline agglutinative blend (`showino`, `2x` by `mira`):**
  - Appears in `biletiga showino pahegopa chularoko shabuvu; ...` — a phonotactically legal CV blend of `shoheme` (negation) + `-no` (past/memory evidential).

---

## 3. Living Language Policy (Path 1: Prescriptive Spec + Spoken Runtime Mode)

Because **Talking Sculptures** is an artistic and documentary project rather than a rigid software protocol, we adopt **Path 1** (zero retraining, zero risk to the 6 finished `Personality-LoRAs`):

1. **Keep `../talezo/` v1.0 frozen as the Prescriptive Spec:** The language *given* to the sculptures remains untouched and reproducible.
2. **Keep `Talezo-9B` and all 6 `Personality-LoRAs` frozen:** No continual fine-tune is required because the models already exhibit these living behaviors spontaneously.
3. **Define a "Spoken Talezo" Live Runtime Validator Mode (Workstream B):**
   - **Always allow:** Multi-sentence turns (split on `.` and validate each sentence independently).
   - **Optionally allow & log (Spoken Drift flag):**
     - `shi;` mid-turn discourse linking (logged as emergent reanalysis, not dropped).
     - **Context-valid CV blends/coinages:** Phonotactically legal CV tokens conjugated with valid Talezo morphology that make sense in context (such as `showino` or newly coined CV roots inflected with valid evidentials) may be logged as living neologisms rather than hard-censored.
   - **Always reject & retry (up to 4 retries before committing to shared `Context:`):**
     - Illegal non-CV clusters (e.g., `glasheyeri`), obvious vowel-drop typos (`henozpa`), malformed clause structure, and verbatim cross-speaker echoing (Pitfall 4 in [`talezo_9b_empirical_findings.md`](talezo_9b_empirical_findings.md)).

This preserves clean, non-contagious live conversation over 6-hour gallery runs while documenting — rather than erasing — how the sculptures bend and extend their own language.
