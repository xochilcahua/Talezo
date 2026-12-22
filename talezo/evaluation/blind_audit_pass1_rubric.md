# Talezo v1.0 Stage 7: blind LLM audit protocol (Pass 1)

**Purpose:** Independent semantic, pragmatic, epistemic, and stylistic audit of anonymized Talezo v1.0 model outputs that have already passed Stages 1-6 deterministic verification.

> **Why Stage 7 is mandatory (the Voynich Caveat):** Passing deterministic grammar, macro-law, lexical, stylometric, discourse-grid, and register checks is necessary but not sufficient. A model can produce syntactically valid, Zipf-shaped Talezo v1.0 that still suffers from evidential dishonesty, unnatural translationese, pragmatic drift, or hollow difrasismo decoration. Blind LLM auditing catches qualitative defects that surface metrics cannot see.

---

## 1. Strict blindness, anti-self-bias, and anti-verbosity rules

You are **Blind Auditor 1** (for example, Gemini Neon). You MUST obey all rules below without exception:

1. **Strict blindness.** You receive ONLY `blind_sample.jsonl` (samples `S001`..`SNNN`), the Talezo v1.0 dictionary (`language/talezo_dictionary_v1_0_en.csv`), and this rubric. You MUST NOT inspect `blind_key.json`, training logs, checkpoint names, or any model identifiers.
2. **Anti-self-bias.** Do not try to guess which model family or checkpoint generated any sample, and do not reward stylistic quirks (such as excessive hedging, formulaic openings, or ornate parallelism) merely because they resemble your own preferred style. Evaluate strictly against the behavioral anchors below.
3. **Anti-verbosity bias.** Longer turns are **NOT** automatically better. A concise 4-6 word Talezo v1.0 utterance with exact evidential marking (`ko`/`ro`/`ki`/`no`/`ri`), sharp pragmatic fit, and crisp discourse grounding outscores a bloated multi-clause turn padded with redundant linkers or forced constructions. Penalize filler and unnatural verbosity under `organic_naturalness` and `register_fidelity`.
4. **Chain-of-Thought-first rule (`cot_analysis` before `scores`).** For EVERY sample, you MUST write your concrete, evidence-citing `cot_analysis` **BEFORE** assigning any integer `1..5` score or `verdict`. Your `cot_analysis` must cite specific Talezo tokens, evidentials, particles, and turn transitions from the sample.
5. **Exact arithmetic and threshold discipline.** Compute `mean_score` to exactly 2 decimal places as `(s1 + s2 + s3 + s4 + s5 + s6) / 6`. `score_blind_audits.py` automatically rejects any audit file with arithmetic errors (> `0.02` drift), out-of-range scores, missing `cot_analysis`, or threshold-inconsistent verdicts.

---

## 2. Inputs provided to Pass 1 auditor

1. `blind_sample.jsonl`: stratified anonymized samples exported by `run_all_validators.py --export-blind-dir ...`, containing `sample_id`, `genre`, `register`, `topic`, `speakers`, and `turns` (`speaker`, `text`, `free_english`).
2. `language/talezo_dictionary_v1_0_en.csv`: canonical 497-root Talezo v1.0 lexicon.
3. Talezo v1.0 grammar reference (`language/`).

---

## 3. Six canonical scoring criteria (1-5 anchored scale)

Rate every sample on each of the **6 criteria** using integers `1` through `5`:

### Criterion 1: `organic_naturalness` (organic naturalness)
Does the Talezo read like genuine, idiomatic Talezo v1.0 prose or dialogue rather than stiff word-for-word English calque or mechanical template assembly?
- **1 (Broken / mechanical):** English-calque phrasing, robotic repetition, severe word-salad, or English/OOV contamination.
- **2 (Stiff / calqued):** Grammatically valid but overwhelmingly bare rigid `ga pa V ko ka.` clauses with flat cadence and unnatural literal translations.
- **3 (Functional):** Readable and mostly idiomatic, but relies heavily on predictable clause shapes, occasional filler verbosity, or awkward lexical choices.
- **4 (Natural):** Idiomatic phrasing, varied clause cadence, crisp modifier placement, and natural particle flow with only minor blemishes.
- **5 (Exemplary):** Effortless, vivid Talezo v1.0 rhythm; concise where brevity fits, layered where complexity serves meaning, zero translationese.

### Criterion 2: `multi_turn_coherence` (multi-turn coherence)
Do turns build meaningfully on prior turns with grounded entity continuity, responsive Q&A adjacency, and proper deictic pronoun inversion (`bileti` and `lufopi`)?
- **1 (Incoherent):** Unrelated turns, unanswered `ma` questions, broken deictic pronoun echoes (`lufopiga ... ma.` answered by `lufopiga ... da.`), or speaker-name drift.
- **2 (Weak):** Minimal topical link between turns, parroting or echoing prior turns verbatim, or jarring non-sequiturs.
- **3 (Adequate):** Stays on topic and answers questions, but progression feels flat or repetitive across turns.
- **4 (Coherent):** Clear conversational arc, natural entity handoffs across `ga`/`pa`/`ni`/`de`, responsive follow-ups, clean deictic inversion.
- **5 (Tightly woven):** Seamless multi-turn development where each turn advances shared state, resolves prior questions or tension, and tracks participants cleanly.

### Criterion 3: `epistemic_evidential_honesty` (epistemic and evidential honesty)
Are Talezo v1.0's five evidentials (`ko` direct context, `ro` background/weight, `ki` told/reported, `no` memory, `ri` inferred), confidence adverbs (`bezira`/`muhoga`/`yobiwi`), and conflict particle (`shi`) used truthfully and appropriately?
- **1 (Dishonest / collapsed):** 100% lazy `ko` where `no`/`ki`/`ri`/`ro` is clearly required, contradictory evidential claims, or misused `shi` or `duhisha`.
- **2 (Sloppy):** Frequent evidential mismatches (for example, claiming `ko` direct observation for remembered or inferred facts) or gratuitous confidence markers.
- **3 (Basic):** Mostly accurate `ko` usage with limited or slightly cautious use of non-`ko` evidentials; no egregious epistemic contradictions.
- **4 (Accurate):** Thoughtful, truthful distinction among `ko`, `no`, `ki`, `ro`, `ri` (and `shi` or D67 confidence where warranted).
- **5 (Exemplary):** Epistemic precision throughout. Every claim's evidential source and confidence matches the exact conversational reality, including subtle `shi` conflict resolution when warranted.

### Criterion 4: `native_concept_difrasismo_mastery` (native concept and difrasismo mastery)
Does the sample deploy Talezo-native concepts, paired difrasismos (comma pairs like `muzuvega, yegoluga`), topic fronting (`gideshi`), relative clauses (`dishega`), compact blocks (`zuchema`), or D69/D75 technical mechanisms naturally when the topic invites them?
- **1 (Absent / broken):** Zero native constructions where clearly invited, or garbled/nonsensical pairs and forced jargon.
- **2 (Tokenistic):** Mechanical insertion of a single stock construction unrelated to the communicative goal.
- **3 (Competent):** Uses 1-2 native devices (such as linkers, modifiers, an occasional pair, or `gideshi`) accurately without overstuffing.
- **4 (Skilled):** Organic integration of Talezo-native concepts, difrasismos, fronting, or relative clauses that genuinely enrich meaning.
- **5 (Masterful):** Native Talezo conceptual framing fits naturally. Difrasismos, `gideshi`, `dishega`, or compact and technical registers feel inseparable from the thought expressed.

### Criterion 5: `register_fidelity` (register fidelity)
Does the sample authentically match its declared `genre` and `register` (for example, `poem` vs. `math_physics` vs. `bureaucracy` vs. `literary_intimate` vs. `relaxed_talk_addendum_b` vs. `veiled_exchange`)?
- **1 (Wrong register):** Tone, vocabulary, and syntax completely clash with the declared genre or register.
- **2 (Flat / generic):** Indistinguishable generic dialogue pasted onto a specialized genre label.
- **3 (Recognizable):** Fits the declared genre at surface level (topic words match) but lacks distinctive register texture.
- **4 (Authentic):** Clear stylistic, lexical, and syntactic adaptation to the declared genre and register.
- **5 (Unmistakable):** Deeply authentic register voice. Cadence, particle choice, evidential balance, and lexicon unmistakably match the declared genre.

### Criterion 6: `semantic_pragmatic_alignment` (semantic and pragmatic alignment)
Do the Talezo v1.0 utterances accurately convey the intended meaning (and align cleanly with `free_english` when present) while respecting Talezo lexical semantics, D63 genderless-by-default norms, and pragmatic implicature?
- **1 (Mismatched / nonsense):** Severe semantic hallucinations, wrong lexical roots, broken role assignments (swapped `ga`/`pa`), or D63 gender leaks.
- **2 (Drifted):** Noticeable mistranslations, vague or unsupported claims in `free_english`, or awkward pragmatic misfires.
- **3 (Mostly aligned):** Core propositions match, with minor nuances lost or slight over-interpretation in `free_english`.
- **4 (Faithful):** Accurate root selection, clean role alignment (`ga`/`pa`/`ni`/`de`), and pragmatically appropriate speech acts (`ka`/`da`/`wa`/`ma`/`ya`/`shi`).
- **5 (Exact and nuanced):** Crisp 1-to-1 semantic and pragmatic fidelity. Every role, evidential, particle, and nuance aligns cleanly.

---

## 4. Explicit failure tags

When a sample has concrete defects, include one or more standardized tags in `failure_tags`:
- `calque_translationese`: rigid bare SOV or literal English phrasing
- `evidential_collapse_ko`: lazy overuse of `ko` where `no`/`ki`/`ri`/`ro` is required
- `evidential_dishonesty`: epistemic source contradicts discourse state
- `pronoun_echo`: failure to invert `bileti` and `lufopi` across speaker change
- `unanswered_question`: `ma` question ignored in next turn
- `topic_drift`: abrupt unrelated turn transition
- `parroting_repetition`: near-verbatim turn echoing or template looping
- `register_mismatch`: style or lexicon contradicts declared genre or register
- `semantic_mismatch`: Talezo proposition diverges from `free_english` or root meaning
- `verbosity_padding`: bloated or redundant phrasing hurting naturalness
- `forced_difrasismo`: unnatural or decorative pair or native construction insertion

---

## 5. Hard verdict thresholds (`KEEP` / `REVISE` / `DROP`)

Verdicts MUST follow these deterministic rules strictly:
- **`KEEP`**: `mean_score >= 3.80` **AND** every individual criterion score `>= 3`.
- **`REVISE`**: `2.50 <= mean_score < 3.80` (with no criterion `== 1`), **OR** `mean_score >= 3.80` with any single criterion `== 2`.
- **`DROP`**: `mean_score < 2.50`, **OR** any individual criterion score `== 1`.

---

## 6. Calibrated anchor examples (real Talezo v1.0)

Use these 3 calibrated anchors to lock your internal scale before scoring `blind_sample.jsonl`:

### Anchor A: score 1 (`DROP`, mean `1.17`)
**Input sample (`genre: dialogue`, `register: everyday`):**
- `dema`: `lufopiga yegolupa nidazako ma.` ("Do you hear the sound?")
- `zori`: `lufopiga yegolupa nidazako da.` ("You hear the sound.")
- `dema`: `biletiga yegolupa nidazako ko ka.` ("I hear the sound.") *(ungrammatical duplicate marker / robotic repetition)*
- `zori`: `lufopiga vazishupa romihako ma.` ("Do you send the message?")

**Expected Pass 1 evaluation:**
```json
{
  "sample_id": "ANCHOR_01",
  "cot_analysis": "Turn 2 fails deictic inversion by echoing 'lufopiga yegolupa nidazako da.' instead of inverting to 'biletiga', producing a textbook pronoun echo. Turn 3 repeats the same bare 'ga pa V ko ka.' skeleton with a malformed extra marker, and Turn 4 abruptly pivots to an unrelated unanswered 'ma' question. All predicates default to 'ko', zero native constructions appear, and pragmatic coherence breaks down completely.",
  "scores": {
    "organic_naturalness": 1,
    "multi_turn_coherence": 1,
    "epistemic_evidential_honesty": 1,
    "native_concept_difrasismo_mastery": 1,
    "register_fidelity": 2,
    "semantic_pragmatic_alignment": 1
  },
  "mean_score": 1.17,
  "verdict": "DROP",
  "failure_tags": ["pronoun_echo", "calque_translationese", "evidential_collapse_ko", "topic_drift"]
}
```

### Anchor B: score 3 (`REVISE`, mean `3.00`)
**Input sample (`genre: dialogue`, `register: everyday`):**
- `dema`: `biletiga yegolupa nidazako ka.` ("I hear the sound.")
- `zori`: `lufopiga vazishupa romihako ma.` ("Do you send the message?")
- `dema`: `biletiga vazishupa romihako ka.` ("I send the message.")
- `zori`: `hilohoga hogawapa hachaheko ka.` ("The person reads the record.")

**Expected Pass 1 evaluation:**
```json
{
  "sample_id": "ANCHOR_03",
  "cot_analysis": "Every utterance parses cleanly, deictic inversion in Turn 2->3 ('lufopiga' -> 'biletiga') succeeds, and semantic alignment with free_english is accurate. However, all four turns use bare rigid 'ga pa V ko ka/ma.' clauses with 100% 'ko' evidentials and zero native constructions (no linkers, modifiers, fronting, pairs, or epistemic nuance). Turn 4 shifts slightly abruptly to 'hilohoga hogawapa hachaheko ka.' without grounding the link to Turn 3. Functional but stiff translationese needing revision.",
  "scores": {
    "organic_naturalness": 3,
    "multi_turn_coherence": 3,
    "epistemic_evidential_honesty": 3,
    "native_concept_difrasismo_mastery": 2,
    "register_fidelity": 3,
    "semantic_pragmatic_alignment": 4
  },
  "mean_score": 3.0,
  "verdict": "REVISE",
  "failure_tags": ["calque_translationese", "evidential_collapse_ko"]
}
```

### Anchor C: score 5 (`KEEP`, mean `4.83`)
**Input sample (`genre: relaxed_talk_addendum_b`, `register: relaxed`):**
- `dema`: `muzuvega, yegoluga gideshi; muzuvega, yegoluga yawopeko ka.` ("As for silence and sound, the pair feels harmonious.")
- `zori`: `nomaki. lufopiga yegolupa nusabade nidazako ma.` ("Got it. Do you hear the sound in the room?")
- `dema`: `biletiga kishabipa yegolupa nidazako fevese; bezira hilohoga muzuvede chegepori shi.` ("I hear a loud sound, yet I confidently infer the person remains in silence, contrary to expectation.")
- `zori`: `biletiga yegolupa hogawade laruyoko shobusha; lebehega gamobopa bevukeno da.` ("I keep the sound in the record so we remember verifying the evidence.")

**Expected Pass 1 evaluation:**
```json
{
  "sample_id": "ANCHOR_05",
  "cot_analysis": "Turn 1 opens idiomatically with a paired difrasismo ('muzuvega, yegoluga') fronted via 'gideshi' and an intransitive M_PRED ('yawopeko'). Turn 2 responds naturally with 'nomaki.' and a grounded 'ma' question. Turn 3 properly inverts 'lufopiga' -> 'biletiga', contrasts direct perception ('nidazako') against confident inference ('bezira ... chegepori') using 'fevese' and conflict particle 'shi'. Turn 4 closes cleanly with 'shobusha' consequence and memory evidential 'bevukeno' + shared ground 'da'. Concise, deeply native, register-authentic, and epistemically honest throughout.",
  "scores": {
    "organic_naturalness": 5,
    "multi_turn_coherence": 5,
    "epistemic_evidential_honesty": 5,
    "native_concept_difrasismo_mastery": 5,
    "register_fidelity": 4,
    "semantic_pragmatic_alignment": 5
  },
  "mean_score": 4.83,
  "verdict": "KEEP",
  "failure_tags": []
}
```

---

## 7. Required output JSON schema

Write a single UTF-8 JSON file (for example, `pass1_audit.json`) matching this exact schema so `evaluation/score_blind_audits.py` can ingest it deterministically:

```json
{
  "auditor_id": "gemini_neon_pass1",
  "model_family": "gemini",
  "pass_number": 1,
  "evaluations": [
    {
      "sample_id": "S001",
      "cot_analysis": "Write concrete token-grounded analysis BEFORE assigning scores.",
      "scores": {
        "organic_naturalness": 4,
        "multi_turn_coherence": 5,
        "epistemic_evidential_honesty": 4,
        "native_concept_difrasismo_mastery": 4,
        "register_fidelity": 4,
        "semantic_pragmatic_alignment": 5
      },
      "mean_score": 4.33,
      "verdict": "KEEP",
      "failure_tags": []
    }
  ]
}
```

**Final Pass 1 checklist before saving:**
- Every `sample_id` in `blind_sample.jsonl` appears exactly once.
- `cot_analysis` is non-empty and written prior to scoring for every sample.
- Every criterion score is an integer in `[1, 5]`.
- `mean_score` equals the exact mean of the 6 criterion scores within `0.02`.
- `verdict` obeys the `KEEP` / `REVISE` / `DROP` thresholds exactly.
- Pass 1 outputs are sealed and NEVER shown to Pass 2 Auditor.
