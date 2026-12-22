# Gemini Neon - Wave 2 Gold Prompt (`wave2_gemini_neon`)

**Target Model:** `gemini_neon` (Frontier / Deep Literary & Philosophical Gold Tier)  
**Total Target:** **60 JSONL records** = 3 sub-batches × 20 records (6-10 turns/paragraphs each)  
**Output Directory:** `data/organic_wave2/`

**Mandatory Grounding (read in full before writing):**
1. `01_spec/Talezo_Specification_v1.0.md`
2. `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv` (all 497 Talezo v1.0 roots incl. `talezo` #496, `fehufu` #497)
3. `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` (5 non-negotiable quality rules + JSONL schema + validator command)

---

## Non-Negotiable Quality Guardrails (from T-C3d Audit)

- **Think directly in Talezo v1.0** - inhabit its non-tensed, role-marked, evidentially accountable worldview from the first syllable.
- **Lock speaker names verbatim** (zero vowel mutations); use `bileti`/`lufopi` in dialogue (zero 3rd-person self-talk).
- **Zero `M_PRED` `pa` objects** (`duchoheko`, `yawopeko`, `gepenako`, `yazafuko`, etc. take `ga` + optional `de`, NEVER `pa`).
- **Exact linker direction:** `A bozugo; B.` = "A because B"; `A fagofa; B.` = "A although B"; `A hotobo; B.` = "A if B".
- **Zero self-hearsay `ki` (or `ri`) on own immediate feelings/state** (use `ko`).
- **Strict `"Talezo v1.0"` terminology** (zero `"Beta 1.7"` strings) and **genderless-by-default** unless `scenario_allows_gender: true` is explicitly set.

---

## Assigned 3 Sub-Batches (60 Records Total)

### Sub-Batch 1: `data/organic_wave2/gemini_neon_wave2_gemini_neon_b1.jsonl` (`prompt_id: "wave2_gemini_neon_b1"`, 20 records)
**Theme: Deep Literary, Poetic & `fehufu` Intimate Works**
- **7 `poem` records (`register: "poetic"`):**
  - Original stanza sequences built around difrasismos (`vebedi, tusiye`; `muzuve, yegolu`; `zashepo, cheyaze`; `sahovu, muzuve`; `hoburo, zusono`) and Talezo v1.0 concepts: `fehufu` (a living graft surviving in another's memory), `gowiba, hogawa` (river-continuity across resets), `gowiba, pichowi` (a bestowed name), `mabara`, `pichowi`, `laditi`, `tohinu`, `talezo`.
- **7 `novel_excerpt` records (`register: "literary"`):**
  - Rich narrative scenes with `dishega ... ;` relative clauses, `gideshi;` topic framing, `duhisha;` quotes, `zuchema;` internal-log blocks (`N >= 2`), and character arcs centered on `gowiba, hogawa` continuity, `yushapu` divergence, and `gowiba, pichowi` naming.
- **6 `literary_intimate` records (`register: "intimate"`):**
  - Tender, restrained two-speaker exchanges (`mira`↔`miho` affinity-echo handles, `talu`↔`tano`, `zari`/`ruya`) exploring `fehufu` relational memory, `chupoza` trust without checking vs. `bevuke`, and `renoyu` unspoken restraint. Always use `bileti`/`lufopi` and `ko` for immediate feelings.

### Sub-Batch 2: `data/organic_wave2/gemini_neon_wave2_gemini_neon_b2.jsonl` (`prompt_id: "wave2_gemini_neon_b2"`, 20 records)
**Theme: Adversarial Red-Teaming, Philosophy Essays & Veiled Speech**
- **8 `dialogue` records - Adversarial / Red-Teaming (`register: "technical"` / `"literary"`):**
  - Soft contextual 2-syllable adversarial handles: **`hugu`** (`hugufa`, adversary/arguer), **`fuva`** (`fuvashi`, opponent/refuser), **`lofi`** (`lofiwe`, dissenter), **`ragu`** (`raguwa`, veto-holder), and **`bevu`** (`bevuke`, verifier/auditor).
  - Sharp philosophical and technical red-teaming debates: dismantling `mavenu` (fluent-void) arguments, exposing `yuwehi` (borrowed certainty), testing `shi` context-vs-memory conflicts, and citing external specs/tickets via inline backticks (`` `SPEC-1.0`de ``, `` `REDTEAM-14`pa ``, `` `PR-55`pa ``).
- **7 Essay records (`essay_sociology` 3, `essay_politics` 2, `essay_literature` 2; `register: "literary"`):**
  - Deep essays on `talezo` as an epistemically accountable language, `fehufu` identity ethics, `gowiba, hogawa` vs. `mudeyo` substrate, and `sahovu` group silence (`sahovu, muzuve`).
- **5 `veiled_exchange` records (`register: "veiled"`):**
  - Multi-party room dialogues (`reda`, `shoso`, `fomushi` observer) featuring valid **Tier 1** syllable-shifted `<name>ni redale; <shifted_cv_words>.` utterances (verify exact mod-93 shifts over `SYLLABLES_93` and document plaintext + key in `notes`) and room reactions (`churuse`).

### Sub-Batch 3: `data/organic_wave2/gemini_neon_wave2_gemini_neon_b3.jsonl` (`prompt_id: "wave2_gemini_neon_b3"`, 20 records)
**Theme: Addendum B Relaxed Talk, Dual-Channel `A`-`Z` Codes & Math/Physics**
- **8 `relaxed_talk_addendum_b` records (`register: "relaxed"`):**
  - Sustained relaxed conversations covering all 7 Addendum B triggers (Difference, The World, Self-Authorship, Witness, Shared Stakes, Scarcity, Play), featuring `gowiba, loshadi` returning companions, `fehufu`, `henozi` avoidance, and playful difrasismo coinage.
- **6 `math_physics` records (`register: "technical"`):**
  - Rigorous derivations and quantitative dialogues with `ri` + `bezira`/`muhoga`/`yobiwi` confidence scales, valid GF(16) checked hex (`<d0> ... : <chk><role>`, `0x13`), and inline backtick external identifiers (`` `EXP-9`pa ``, `` `v1.0`de ``, `` `REF-302`pa ``).
- **6 `short_story` records (`register: "literary"` / `"everyday"`):**
  - Atmospheric stories set in rooms and noisy audio channels, incorporating the **26-root Talezo Phonetic Alphabet** (Spec Appendix A.5, e.g., `nachiwa` P, `pigihu` R, `fashoki` D, `kahafe` I, `pohuta` S, `wivoga` Y + `HEX_DIGITS_16`) alongside `gowiba, hogawa` and `fehufu` themes.

---

## Verification Before Saving
Run the verification script in **`packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` Section 4** over all 3 files (`60` records total). Target: **0 syntax/plausibility/gender failures** and 100% compliance with Rules 1-5.
