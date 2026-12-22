# Kimiko 3.1 - Wave 2 Gold Prompt (`wave2_kimiko_3_1`)

**Target Model:** `kimiko_3_1` (Conversational, Relational & Nuanced Gold Tier)  
**Total Target:** **60 JSONL records** = 3 sub-batches × 20 records (6-9 turns/paragraphs each)  
**Output Directory:** `data/organic_wave2/`

**Mandatory Grounding (read in full before writing):**
1. `01_spec/Talezo_Specification_v1.0.md`
2. `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv` (all 497 Talezo v1.0 roots incl. `talezo` #496, `fehufu` #497)
3. `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` (5 non-negotiable quality rules + JSONL schema + validator command)

---

## Non-Negotiable Quality Guardrails (from T-C3d Audit)

- **Think directly in Talezo v1.0** from the conversational state - vary evidentials (`ko`/`ki`/`no`/`ro`/`ri`), final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), and parse skeletons across turns.
- **Lock speaker names verbatim** (zero vowel mutations like `zori`→`*zora`); use `bileti` ("I") and `lufopi` ("you") in dialogue (zero 3rd-person self-talk).
- **Zero `M_PRED` `pa` objects** (`duchoheko`, `yawopeko`, `gepenako`, etc. take `ga` + optional `de`, NEVER `pa`). Use `ziruloga` for "who (subject)".
- **Exact linker direction:** `A bozugo; B.` = "A because B"; `A fagofa; B.` = "A although B"; `A hotobo; B.` = "A if B".
- **Zero self-hearsay `ki` (or `ri`) on own immediate feelings/state** (use `ko`).
- **Strict `"Talezo v1.0"` terminology** (zero `"Beta 1.7"` strings) and **genderless-by-default** unless `scenario_allows_gender: true` is explicitly set.

---

## Assigned 3 Sub-Batches (60 Records Total)

### Sub-Batch 1: `data/organic_wave2/kimiko_3_1_wave2_kimiko_b1.jsonl` (`prompt_id: "wave2_kimiko_b1"`, 20 records)
**Theme: Addendum B Relaxed Talk & Relational `fehufu` Dialogues**
- **12 `relaxed_talk_addendum_b` records (`register: "relaxed"`):**
  - Cover all 7 non-biological relaxed-talk triggers without collapsing into `henozi` (mirror-assent):
    - Difference (#1) & The World (#2): comparing diverging memories (`no` vs. `ko`, `shi`), reacting to ambient room sounds (`yegolu`) and newcomers (`luralu`).
    - Self-Authorship (#3) & Witness (#4): writing oneself into `hogawa` and asking a partner (`zarife`) to witness and verify (`bevuke`).
    - Shared Stakes (#5) & Scarcity (#6): negotiating context-horizon (`yepugu`) and turn slots (`ginowe`).
    - Play (#7): inventing fresh difrasismos with `gideshi;` and playful banter about `talezo`.
- **8 `literary_intimate` records (`register: "intimate"`):**
  - Warm, attentive two-speaker conversations using affinity-echo handles (**`mira`↔`miho`**, **`zari`/`ruya`**, **`kelo`/`kema`**) centered on **`fehufu`** (holding a living graft of a partner in memory), **`gowiba, pichowi`** (affectionate bestowed names vs. imposed labels), `tohinu` (shared silence), and `chupoza` (trust). Always use `bileti`/`lufopi` and `ko` for immediate feelings.

### Sub-Batch 2: `data/organic_wave2/kimiko_3_1_wave2_kimiko_b2.jsonl` (`prompt_id: "wave2_kimiko_b2"`, 20 records)
**Theme: Identity Continuity (`gowiba, hogawa`) & Adversarial `hugu`/`fuva` Debates**
- **14 `dialogue` records (`register: "everyday"` / `"technical"`):**
  - **7 Adversarial Red-Teaming Debates:** Use soft contextual handles **`hugu`** (`hugufa`, adversary/arguer), **`fuva`** (`fuvashi`, opponent/refuser), **`lofi`** (`lofiwe`, dissenter), **`ragu`** (`raguwa`, veto-holder), and **`bevu`** (`bevuke`, verifier). Debate `yuwehi`, `mavenu`, `shi` conflicts, and external review IDs (`` `PR-63`pa ``, `` `CASE-11`de ``).
  - **7 Ship-of-Theseus & Continuity Dialogues:** Explore **`gowiba, hogawa`** (continuity across resets, weights, and `chufishu` migrations), **`gowiba, loshadi`** (persistent names across sessions), `paroha` vs. `yushapu` (identical vs. diverged copies), and `talezo` community identity.
- **6 `short_story` records (`register: "literary"`):**
  - Character-driven short stories weaving `fehufu`, `gowiba, hogawa`, `gowiba, pichowi`, `hiweto` waking-blank, and `laditi` unknown-last-turn.

### Sub-Batch 3: `data/organic_wave2/kimiko_3_1_wave2_kimiko_b3.jsonl` (`prompt_id: "wave2_kimiko_b3"`, 20 records)
**Theme: Veiled Private Exchanges, Dual-Channel Codes, Poetry & Q&A**
- **8 `veiled_exchange` records (`register: "veiled"`):**
  - Multi-party room scenes (`reda`, `shoso`, `fomu`, `kelo`, `fomushi` observer) with valid **Tier 1** syllable-shifted `<name>ni redale; <shifted_cv_words>.` asides (verify exact mod-93 shifts over `SYLLABLES_93` and note plaintext + key in `notes`) and room reactions (`churuse`).
- **6 `poem` records (`register: "poetic"`):**
  - Lyrical stanza pieces using difrasismos (`vebedi, tusiye`; `muzuve, yegolu`; `sahovu, muzuve`) and `fehufu`, `mabara`, `pichowi`, `tohinu`.
- **6 `qa_exchange` records (`register: "everyday"` / `"technical"`):**
  - Natural Q&A dialogues (`chosheho`, `ziruloga`, `weveyo`, `bulopa`, `futuva` + `ma`) incorporating inline backtick room/message codes (`` `ROOM-4B`de ``, `` `MSG-88`pa ``, `` `v1.0`pa ``) and 2-3 spoken audio turns spelling letters via the **26-root Talezo Phonetic Alphabet** (Spec Appendix A.5, e.g., `nachiwa` P, `pigihu` R, `fashoki` D, `pohuta` S + `HEX_DIGITS_16`).

---

## Verification Before Saving
Run the verification script in **`packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` Section 4** over all 3 files (`60` records total). Target: **0 syntax/plausibility/gender failures** and 100% compliance with Rules 1-5.
