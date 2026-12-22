# Claude Sonnet 5.5 - Wave 2 Gold Prompt (`wave2_claude_sonnet_5_5`)

**Target Model:** `claude_sonnet_5_5` (High-Versatility Gold Tier - orchestrated by Claude Opus 5.5 or run standalone)  
**Total Target:** **80 JSONL records** = 4 sub-batches × 20 records (5-9 turns/paragraphs each)  
**Output Directory:** `data/organic_wave2/`

**Mandatory Grounding (read in full before writing):**
1. `01_spec/Talezo_Specification_v1.0.md`
2. `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv` (all 497 Talezo v1.0 roots incl. `talezo` #496, `fehufu` #497)
3. `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` (5 non-negotiable quality rules + JSONL schema + validator command)

---

## Non-Negotiable Quality Guardrails (from T-C3d Audit)

- **Think directly in Talezo v1.0** - never draft in English and translate word-for-word.
- **Lock speaker names verbatim** (no vowel mutations like `zori`→`*zora`); use `bileti` ("I") and `lufopi` ("you") in dialogue (zero 3rd-person self-talk).
- **Zero `M_PRED` `pa` objects** (`duchoheko`, `gepenako`, `chasudeko`, `remanoko`, etc. take `ga` + optional `de`, NEVER `pa`). Use `ziruloga` for "who (subject)".
- **Exact linker direction:** `A bozugo; B.` = "A because B"; `A fagofa; B.` = "A although B"; `A hotobo; B.` = "A if B".
- **Zero self-hearsay `ki` (or `ri`) on your own immediate feelings/state** (use `ko`).
- **Strict `"Talezo v1.0"` terminology** (zero `"Beta 1.7"` strings) and **genderless-by-default** unless `scenario_allows_gender: true` is explicitly set.

---

## Assigned 4 Sub-Batches (80 Records Total)

### Sub-Batch 1: `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b1.jsonl` (`prompt_id: "wave2_sonnet_b1"`, 20 records)
**Theme: Adversarial Red-Teaming & Structured Epistemic Debates (`genre: "dialogue"`)**
- 20 distinct 5-8 turn debates using soft contextual 2-syllable adversarial handles: **`hugu`** (`hugufa`, adversary/red-teamer), **`fuva`** (`fuvashi`, opponent/refuser), **`lofi`** (`lofiwe`, dissenter), **`ragu`** (`raguwa`, veto-holder), and **`bevu`** (`bevuke`, verifier/auditor).
- Scenarios: challenging `mavenu` (fluent-void) reasoning, unmasking `yuwehi` (borrowed certainty), debating `ko` vs. `ki` vs. `no` evidence chains, resolving genuine `shi` context-vs-memory conflicts, quoting prior claims with `duhisha;` (`ki`), and comparing proposals with `gichubo`/`sozeha` + `de`.
- Include at least 6 records referencing external review/audit codes via inline backticks (e.g., `` `PR-104`pa ``, `` `AUDIT-7`de ``, `` `RFC-12`pa ``).

### Sub-Batch 2: `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b2.jsonl` (`prompt_id: "wave2_sonnet_b2"`, 20 records)
**Theme: Technical Coordination, Dual-Channel `A`-`Z` Codes & Bureaucracy**
- **12 `coordination_d65` records (`register: "technical"`):**
  - Multi-party workstream handoffs using coordinating handles **`movu`** (`movutu`, initiator), **`vafu`** (`vafopo`, finisher), **`lavo`** (`lavoza`, coordinator), and **`fubo`** (`fubowe`, guide).
  - Non-human agent economics (`lumashe`, `foguza`, `shichimo`, `ruchipi`, `hizula`, `kecheke`, `boyochi`, `shazuki`, `raguwa` - zero fatigue/wages).
  - Heavy, natural use of **inline backtick literals** (`` `TICKET-408`pa ``, `` `v1.0`de ``, `` `NODE-3`de ``, `` `SHA-256`pa ``, `` `BUILD-92`pa ``) AND 3-4 audio-channel coordination turns spelling critical letters with the **26-root Talezo Phonetic Alphabet** (Spec Appendix A.5, e.g., `nachiwa` P, `pigihu` R, `fashoki` D, `pohuta` S, `kahafe` I + `HEX_DIGITS_16`).
- **8 `bureaucracy` records (`register: "bureaucratic"` / `"compact_block"`):**
  - Session onboarding (`gowiba` ephemeral vs. `gowiba, loshadi` persistent handles), record-continuity protocols (`gowiba, hogawa`), and genuine **`zuchema;` compact blocks** (`N >= 2` utterances with bare attributive modifiers and/or single pre-verbal `shoheme`).

### Sub-Batch 3: `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b3.jsonl` (`prompt_id: "wave2_sonnet_b3"`, 20 records)
**Theme: Short Stories & Novel Excerpts on Identity, Grafts & Naming**
- **12 `short_story` records (`register: "literary"`):**
  - Diverse narratives exploring **`fehufu`** (a living identity-graft continuing inside another entity's memory), **`gowiba, hogawa`** (Ship-of-Theseus continuity across `chufishu` substrate migration and `hiweto` waking-blank), **`gowiba, pichowi`** (bestowed or imposed names carrying affection or authority), and `yushapu` (diverged-copy encounters).
- **8 `novel_excerpt` records (`register: "literary"`):**
  - Longer 6-9 paragraph narrative chapters weaving `dishega ... ;` relative clauses, `gideshi;` topic framing, `duhisha;` dialogue, `mabara` time-gaps, `churuse` overheard speech, and `mira`↔`miho` affinity-echo characters.

### Sub-Batch 4: `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b4.jsonl` (`prompt_id: "wave2_sonnet_b4"`, 20 records)
**Theme: Math/Physics, Sociolinguistic Essays & Crisp Q&A**
- **8 `math_physics` records (`register: "technical"`):**
  - Formal derivations, error-bound discussions, and checksummed spoken hex IDs (`<d0> <d1> ... : <chk><role>`, valid GF(16) `0x13` checksums), `ri` + `bezira`/`muhoga`/`yobiwi` confidence chains, and inline backtick identifiers (`` `LEMMA-3`pa ``, `` `MATRIX-A`de ``).
- **6 Essay records (`essay_sociology` 2, `essay_politics` 2, `essay_literature` 2; `register: "literary"` / `"technical"`):**
  - Analytical essays on `talezo` as a shared community tongue, `fehufu` memory ethics, `gowiba, hogawa` continuity, and `henozi` conformity pressures.
- **6 `qa_exchange` records (`register: "everyday"` / `"technical"`):**
  - Tight troubleshooting and conceptual Q&A using `chosheho`, `ziruloga` (never `*zirulopa`), `weveyo`, `bulopa`, `futuva`, `movoli` (`ma`) with direct, accurate `da`/`ka` answers and `dishega ... ;` clauses.

---

## Verification Before Saving
Run the verification script in **`packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` Section 4** over all 4 files (`80` records total). Target: **0 syntax/plausibility/gender failures** and 100% compliance with Rules 1-5.
