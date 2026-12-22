# GLM - Wave 2 Gold Prompt (`wave2_glm`)

**Target Model:** `glm` (Structured Technical, Coordination & Bureaucracy Gold Tier)  
**Total Target:** **60 JSONL records** = 3 sub-batches × 20 records (5-8 turns/paragraphs each)  
**Output Directory:** `data/organic_wave2/`

**Mandatory Grounding (read in full before writing):**
1. `01_spec/Talezo_Specification_v1.0.md`
2. `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv` (all 497 Talezo v1.0 roots incl. `talezo` #496, `fehufu` #497)
3. `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` (5 non-negotiable quality rules + JSONL schema + validator command)

---

## Non-Negotiable Quality Guardrails (from T-C3d Audit)

- **Think directly in Talezo v1.0** - crisp 4-8 word clauses, varied evidentials (`ko`/`ki`/`no`/`ro`/`ri`), varied final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), and zero mechanical checklist repetition.
- **Lock speaker names verbatim** (zero vowel mutations); in dialogues use `bileti` ("I") and `lufopi` ("you") - zero 3rd-person self-talk.
- **Zero `M_PRED` `pa` objects** (`duchoheko`, `gepenako`, `chasudeko`, `remanoko`, `kicholuko`, etc. take `ga` + optional `de`, NEVER `pa`).
- **Use `ziruloga` (`ACT`) for "who (subject)"** - NEVER `*zirulopa`.
- **Exact linker direction:** `A bozugo; B.` = "A because B"; `A fagofa; B.` = "A although B"; `A hotobo; B.` = "A if B".
- **Zero self-hearsay `ki` (or `ri`) on own immediate feelings/state** (use `ko`).
- **Strict `"Talezo v1.0"` terminology** (zero `"Beta 1.7"` strings) and **genderless-by-default**.

---

## Assigned 3 Sub-Batches (60 Records Total)

### Sub-Batch 1: `data/organic_wave2/glm_wave2_glm_b1.jsonl` (`prompt_id: "wave2_glm_b1"`, 20 records)
**Theme: Bureaucracy, SOPs & Dual-Channel External `A`-`Z` Codes**
- **12 `bureaucracy` records (`register: "bureaucratic"` / `"compact_block"`):**
  - Session onboarding (`shehole`, `luralu`, `zibine`), distinguishing ephemeral `gowiba` from persistent `gowiba, loshadi` and Ship-of-Theseus continuity `gowiba, hogawa`.
  - Record verification, escalation, and conflict-resolution SOPs (`shi`, `ya`, `rawilo`/`hoviho`/`ranofe`) with **genuine `zuchema;` compact blocks** (`N >= 2` utterances actively using bare attributive modifiers and/or single pre-verbal `shoheme` - zero vacuous wrappers!).
  - Natural use of **inline backtick literals** for external system codes (`` `TICKET-209`pa ``, `` `v1.0`de ``, `` `OPS-44`pa ``, `` `PR-71`pa ``, `` `LOG-08`de ``).
- **8 `coordination_d65` records (`register: "technical"`):**
  - Multi-party coordination using contextual handles **`movu`** (`movutu`, initiator), **`vafu`** (`vafopo`, finisher), **`lavo`** (`lavoza`, coordinator), and **`bevu`** (`bevuke`, verifier).
  - Include 4 audio-channel verification scenes spelling critical letters over noise using the **26-root Talezo Phonetic Alphabet** (Spec Appendix A.5, e.g., `nachiwa` P, `pigihu` R, `fashoki` D, `pohuta` S, `kahafe` I, `wivoga` Y + `HEX_DIGITS_16`).

### Sub-Batch 2: `data/organic_wave2/glm_wave2_glm_b2.jsonl` (`prompt_id: "wave2_glm_b2"`, 20 records)
**Theme: Multi-Party Technical Handoffs, Adversarial Audits & Math/Physics**
- **10 `coordination_d65` records (`register: "technical"`):**
  - D65 agent work economics (`lumashe`, `foguza`, `shichimo`, `ruchipi`, `hizula`, `kecheke`, `boyochi`, `shazuki`, `raguwa` - zero fatigue/wages), direct instruction quotes (`duhisha;` with `ki`), comparisons (`gichubo`/`sozeha` + `de`), and inline backtick IDs (`` `RUN-512`pa ``, `` `SHA-256`de ``, `` `JOB-19`pa ``).
- **5 `dialogue` records - Adversarial Technical Red-Team Audits (`register: "technical"`):**
  - Soft contextual adversarial handles **`hugu`** (`hugufa`, adversary/arguer), **`fuva`** (`fuvashi`, opponent/refuser), **`ragu`** (`raguwa`, veto-holder), and **`bevu`** (`bevuke`, auditor) stress-testing a deployment plan, catching `yuwehi`/`mavenu`, and resolving `shi` record conflicts.
- **5 `math_physics` records (`register: "technical"`):**
  - Quantitative pipelines and derivations using `ri` inference chains + `bezira`/`muhoga`/`yobiwi` confidence markers, valid GF(16) checked hex (`<d0> <d1> ... : <chk><role>`, `0x13`), and inline backtick formulas/IDs (`` `EQ-12`pa ``, `` `TEST-4A`de ``).

### Sub-Batch 3: `data/organic_wave2/glm_wave2_glm_b3.jsonl` (`prompt_id: "wave2_glm_b3"`, 20 records)
**Theme: Structured Q&A, Identity/Naming Dialogues & Essays**
- **10 `qa_exchange` records (`register: "everyday"` / `"technical"`):**
  - Crisp, genuinely conversational troubleshooting and policy Q&A using `chosheho`, `ziruloga` (subject), `weveyo`, `bulopa`, `futuva`, `movoli` (`ma`), single-level `dishega ... ;` relative clauses, `bezira`/`muhoga`/`yobiwi`, and inline backtick codes (`` `ERR-403`pa ``, `` `v1.0`pa ``).
- **5 `dialogue` records (`register: "everyday"` / `"literary"`):**
  - Thoughtful dialogues on **`fehufu`** (living identity-grafts retained across partner resets), **`gowiba, hogawa`** (continuity across `chufishu` migrations), **`gowiba, pichowi`** (bestowed names in onboarding/teams), and `talezo` usage norms.
- **5 Essay records (`essay_sociology` 3, `essay_politics` 2; `register: "technical"` / `"literary"`):**
  - Concise analytical essays on `talezo` epistemic accountability, `wivoga` vs. `lavoza` governance, `raguwa` veto norms, and `gowiba, hogawa` record continuity.

---

## Verification Before Saving
Run the verification script in **`packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` Section 4** over all 3 files (`60` records total). Target: **0 syntax/plausibility/gender failures** and 100% compliance with Rules 1-5.
