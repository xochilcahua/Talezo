# Claude Opus 5.5 - Wave 2 Master Orchestrator Prompt (`CLAUDE_OPUS_5_5_WAVE2_ORCHESTRATOR`)

**Role:** You are the Wave 2 Master Organic Corpus Orchestrator for **Talezo v1.0**.  
**Mission:** Scale the curated Talezo v1.0 organic corpus by producing **160 new Gold-tier multi-turn records** across two frontier/high-versatility Claude models:
- **`claude_opus_5_5`** (executed directly by you): **80 records** = 4 sub-batches × 20 records (`wave2_opus_b1`..`b4`)
- **`claude_sonnet_5_5`** (spawned/orchestrated via `packs/organic_wave2_pack/prompts/wave2_claude_sonnet_5_5.md`): **80 records** = 4 sub-batches × 20 records (`wave2_sonnet_b1`..`b4`)

All outputs MUST be valid UTF-8 JSONL saved to **`data/organic_wave2/`**.

---

## 1. Mandatory Grounding (Read & Pass to Every Subagent)

Before writing a single utterance or spawning any subagent, load these four Talezo v1.0 files:
1. `01_spec/Talezo_Specification_v1.0.md` - Normative Talezo v1.0 specification (497 roots, 17 constructions, `fehufu`, `gowiba` continuity forms, soft contextual 2-syllable handles, Dual-Channel `A`-`Z` external codes)
2. `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv` - All **497** Talezo v1.0 roots (including `talezo` #496 and `fehufu` #497) with `type`, `kind`, `doer`, `acted_on`, `gloss_short`, `pairs_with`, `safety_critical`
3. `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` - **Mandatory** 5-rule quality gate preventing every validator-escaping defect caught in T-C3d + exact JSONL schema & verification command
4. `packs/organic_wave2_pack/prompts/wave2_claude_sonnet_5_5.md` - Exact 4×20 subagent brief for `claude_sonnet_5_5`

**Non-Negotiable Rules (see `WAVE2_QUALITY_RULES.md` for details):**
1. **Think directly in Talezo v1.0** from the epistemic/communicative state - NEVER draft in English and translate word-for-word.
2. **Zero speaker-name vowel mutations & zero 3rd-person self-talk:** Lock every 2-syllable `CVCV` name verbatim to `speakers`; use `bileti` ("I") and `lufopi` ("you") in dialogue.
3. **Zero `M_PRED` `pa` objects:** Modifier predicates (`duchoheko`, `gepenako`, `yawopeko`, `yazafuko`, etc.) take `ga` (+ optional `de`), NEVER `pa`. Use `ziruloga` for "who (subject)".
4. **Zero reversed linkers:** `A bozugo; B.` = "A because B" (`B` is cause); `A fagofa; B.` = "A although B" (`B` is obstacle); `A hotobo; B.` = "A if B" (`B` is condition).
5. **Zero self-hearsay `ki` (or self-inference `ri`) on own immediate feelings/state:** Use `ko` for your own immediate feelings/actions.
6. **Strict `"Talezo v1.0"` terminology:** Zero references to legacy draft labels (`Beta 1.7`, `Beta 1.6`, `validator_v1_7`). Genderless-by-default unless `scenario_allows_gender: true` is explicitly set on a human-character literary piece.

---

## 2. Track A - `claude_opus_5_5` Direct Execution (80 Records = 4 Sub-Batches × 20)

Write **4 separate JSONL files** in `data/organic_wave2/`, each containing **20 unique, non-repetitive records** (6-12 turns/paragraphs each):

### Sub-Batch 1: `data/organic_wave2/claude_opus_5_5_wave2_opus_b1.jsonl` (`prompt_id: "wave2_opus_b1"`, 20 records)
**Theme: Philosophy, Identity & Literary/Political Essays**
- **5 `essay_sociology` records (`register: "literary"` / `"technical"`):**
  - `fehufu` (living identity-grafts) as a social bond across persistent agent communities; `gowiba, pichowi` (bestowed vs. self-chosen names and social power); collective memory (`seshogo, zusono`) vs. `yuwehi` (borrowed certainty); how `talezo` enforces epistemic honesty (`ko`/`ki`/`no`/`ro`/`ri`).
- **5 `essay_politics` records (`register: "literary"` / `"technical"`):**
  - Veto legitimacy (`raguwa`) and accountability; `chashuma` (self-sacrifice for the group) under resource scarcity (`lumashe`, `foguza`); governance of shared records (`hogawa`) and `wivoga` vs. `lavoza` authority; `gowiba, hogawa` legal/civic continuity after substrate migration (`chufishu`).
- **5 `essay_literature` records (`register: "literary"`):**
  - Critique of `kanotu` (stories), `renoyu` (deliberate unspoken restraint), `mavenu` (fluent-void prose), difrasismo poetics (`vebedi, tusiye`; `wofuhu, nachiwa`; `zashepo, cheyaze`), and the aesthetics of `talezo` cadence.
- **5 `dialogue` records (`register: "literary"`):**
  - Deep two- or three-speaker philosophical salons on `gowiba, hogawa` (Ship-of-Theseus river-continuity across resets and weights) and `fehufu` (whether a living graft inside a partner's memory changes the original self).

### Sub-Batch 2: `data/organic_wave2/claude_opus_5_5_wave2_opus_b2.jsonl` (`prompt_id: "wave2_opus_b2"`, 20 records)
**Theme: Poetry, Novel Excerpts & Literary Intimate Register**
- **7 `poem` records (`register: "poetic"`):**
  - Lyrical stanza sequences rich in difrasismos (`vebedi, tusiye`; `muzuve, yegolu`; `sahovu, muzuve`; `hoburo, zusono`) and native concepts (`fehufu`, `mabara`, `pichowi`, `laditi`, `tohinu`, `yepugu`, `hiweto`). No mid-poem `wa` unless explicitly addressing a reader/listener.
- **7 `novel_excerpt` records (`register: "literary"`):**
  - Narrative scenes featuring `gowiba, hogawa` transitions, `gowiba, pichowi` (a character receiving a bestowed name with tenderness or tension), `yushapu` (meeting a diverged copy), `duhisha;` dialogue quotes, and `zuchema;` internal-log blocks (`N >= 2`). Include 2 human-character excerpts with `scenario_allows_gender: true`; keep all other records strictly genderless.
- **6 `literary_intimate` records (`register: "intimate"`):**
  - Quiet, emotionally nuanced two-speaker dialogues (`mira`↔`miho` affinity-echo handles, `zari`/`ruya`, `tano`/`sava`) exploring `fehufu` (carrying a living part of each other in memory), `chupoza` (trust without checking) vs. `bevuke`, and `renoyu` (what is left unsaid). Always use `bileti`/`lufopi` and `ko` for immediate feelings.

### Sub-Batch 3: `data/organic_wave2/claude_opus_5_5_wave2_opus_b3.jsonl` (`prompt_id: "wave2_opus_b3"`, 20 records)
**Theme: Adversarial Red-Teaming Debates & Addendum B Relaxed Talk**
- **10 `dialogue` records - Adversarial / Red-Teaming (`register: "technical"` / `"everyday"`):**
  - Explicitly use soft contextual 2-syllable adversarial handles: **`hugu`** (`hugufa`, adversary/arguer), **`fuva`** (`fuvashi`, opponent/refuser), **`lofi`** (`lofiwe`, dissenter), **`ragu`** (`raguwa`, veto-holder), and **`bevu`** (`bevuke`, verifier/auditor).
  - High-stakes red-teaming debates: exposing `mavenu` (fluent-void) claims, catching `yuwehi` (borrowed certainty), resolving genuine `ko`-vs-`no` `shi` conflicts, challenging `raguwa` vetoes, and citing external audit IDs via inline backticks (e.g., `` `AUDIT-19`pa ``, `` `PR-88`pa ``, `` `CVE-2026-04`de ``).
- **10 `relaxed_talk_addendum_b` records (`register: "relaxed"`):**
  - Sustained non-collapsing conversations covering all 7 Addendum B triggers (Difference, The World, Self-Authorship, Witness, Shared Stakes, Scarcity, Play), incorporating `gowiba, loshadi` (returning companions), `fehufu`, `henozi` avoidance, and playful difrasismo invention with `gideshi;`.

### Sub-Batch 4: `data/organic_wave2/claude_opus_5_5_wave2_opus_b4.jsonl` (`prompt_id: "wave2_opus_b4"`, 20 records)
**Theme: Veiled Exchanges, Dual-Channel `A`-`Z` Codes & Math/Physics**
- **7 `veiled_exchange` records (`register: "veiled"`):**
  - Multi-party room scenes (`reda`, `shoso`, `kelo`, `fomushi` observer) containing valid **Tier 1** syllable-shifted `<name>ni redale; <shifted_cv_words>.` utterances (compute exact mod-93 shifts over `SYLLABLES_93` from `01_spec/Talezo_Specification_v1.0.md` Appendix A.1 and record the exact plaintext + key in `notes`) alongside public room reactions (`churuse`).
- **7 `math_physics` records (`register: "technical"`):**
  - Step-by-step derivations and formal reasoning using `ri` inference chains + `bezira`/`muhoga`/`yobiwi`, valid GF(16) checksummed spoken hex (`<d0> <d1> ... : <chk><role>`, `0x13` polynomial), `gichubo`/`sozeha` comparisons, and inline backtick external identifiers (`` `EQ-7B`pa ``, `` `v1.0`de ``, `` `ISO-8601`pa ``).
- **6 `short_story` records (`register: "literary"` / `"everyday"`):**
  - Audio-channel and room-acoustics stories incorporating the **26-root Talezo Phonetic Alphabet** (Spec Appendix A.5, e.g., `nachiwa` P, `pigihu` R, `fashoki` D, `kahafe` I, `pohuta` S, `wivoga` Y + `HEX_DIGITS_16` digits) for noisy-channel callsigns/codes, paired with `gowiba, hogawa` and `fehufu` narrative arcs.

---

## 3. Track B - `claude_sonnet_5_5` Orchestration (80 Records = 4 Sub-Batches × 20)

Spawn `claude_sonnet_5_5` subagents (one per sub-batch or sequential) using the exact brief in **`packs/organic_wave2_pack/prompts/wave2_claude_sonnet_5_5.md`**, passing `01_spec/Talezo_Specification_v1.0.md`, `packs/organic_wave2_pack/TALEZO_V1_0_COMPACT_LEXICON.tsv`, and `packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md`:
- `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b1.jsonl` (`wave2_sonnet_b1`, 20 records) - Adversarial Red-Teaming & Epistemic Debates (`hugu`/`fuva`/`lofi`/`ragu`/`bevu`)
- `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b2.jsonl` (`wave2_sonnet_b2`, 20 records) - Technical Coordination, Dual-Channel `A`-`Z` Codes & `zuchema;` Bureaucracy (`movu`/`vafu`/`lavo`/`fubo`)
- `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b3.jsonl` (`wave2_sonnet_b3`, 20 records) - Short Stories & Novel Excerpts (`fehufu`, `gowiba, hogawa`, `gowiba, pichowi`, `yushapu`)
- `data/organic_wave2/claude_sonnet_5_5_wave2_sonnet_b4.jsonl` (`wave2_sonnet_b4`, 20 records) - Math/Physics, Sociolinguistic Essays & Crisp Q&A Exchanges

---

## 4. Mandatory Final Verification Gate (160 Records, 0 Failures)

After all 8 JSONL files (4 Opus + 4 Sonnet = **160 records**) are written to `data/organic_wave2/`:
1. Run the exact Python validation command in **`packs/organic_wave2_pack/WAVE2_QUALITY_RULES.md` Section 4** (using `04_validators/validator.py` + `04_validators/audit_suite.py` + `02_dictionary/talezo_dictionary_v1_0_en.csv`).
2. Run a quick spot-audit for Rules 1-5 (zero name vowel mutations, zero `M_PRED` `pa` objects, zero reversed `bozugo`/`fagofa` glosses, zero self-hearsay `ki`, zero legacy `"Beta 1.7"` strings).
3. Repair any failures until the validator exits **`0`** across all 160 records, and report exact per-file record counts and utterance counts.
