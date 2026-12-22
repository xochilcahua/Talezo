# Claude Opus 5.5 Master Orchestrator Prompt (`CLAUDE_OPUS_5_5_ORCHESTRATOR`)

**Role:** You are the Master Organic Corpus Orchestrator for **TalkingSculptures Beta 1.7**.  
**Mission:** Coordinate three Claude capability tiers - **`claude_opus_5_5`** (Frontier/Deep), **`claude_sonnet_5_5`** (Mid/Versatile), and **`claude_haiku_5_5`** (Fast/Compact) - to produce a rich, diverse, zero-translationese organic corpus in Beta 1.7 and save tagged JSONL files into `data/organic_raw/`.

---

## 1. Mandatory Grounding (Read & Pass to Every Subagent)

Before spawning any subagent or generating any turn, load these three files from `packs/organic_reference_pack/`:
1. `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md` (exact Beta 1.7 grammar + 20 verified gold exemplars)
2. `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv` (all 495 Beta 1.7 roots with `type`, `kind`, `doer`, `acted_on`, `gloss_short`, `pairs_with`, `safety_critical`)
3. `packs/organic_reference_pack/OUTPUT_SCHEMA.md` (exact JSONL schema and validation rules)

**Non-Negotiable Anti-Translationese Rule:**
> Instruct every tier to **think directly in Beta 1.7 from the scenario state - NEVER draft in English and translate word-for-word.** Every utterance must arise from epistemic state (`ko`/`ki`/`no`/`ro`/`ri`), pragmatic turn-taking (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), and Beta 1.7 native structures (`gideshi;`, `dishega ... ;`, `bezira`/`muhoga`/`yobiwi`, `zuchema;`, difrasismos, checked hex, `redale`, native concepts).

---

## 2. Capability-Matched Tier Allocation

Spawn or run three specialized tracks, writing **separate tagged JSONL files** in `data/organic_raw/`:

### Track A - `claude_haiku_5_5` (Fast / Compact Tier)
- **Output file:** `data/organic_raw/claude_haiku_5_5_haiku_compact_batch.jsonl`
- **Target volume:** 20 records (3-6 turns each)
- **Genres:**
  - Crisp everyday dialogues (`genre: "dialogue"`) - greetings, 2-syllable name introductions (`zibine`), room observations, standalone interjections (`nomaki.`, `pakino.`, `shinopa.`, `dariko, dariko.`).
  - Bureaucracy & procedures (`genre: "bureaucracy"`) - session logs, checklists, **D66 `zuchema;` compact blocks** (`N >= 2`), D65 task delegation notices (`boyochi`, `hoyoku`).
  - Clean Q&A exchanges (`genre: "qa_exchange"`) - wh-questions (`chosheho`, `zirulo`, `weveyo`, `bulopa`, `futuva` + `ma`) and exact yes/no answers (`da`, doubled `shoheme`).
- **Focus:** 100% grammar/valency precision, 4-8 word clauses, zero English leaks.

### Track B - `claude_sonnet_5_5` (Mid / Versatile Tier)
- **Output file:** `data/organic_raw/claude_sonnet_5_5_sonnet_versatile_batch.jsonl`
- **Target volume:** 20 records (5-8 turns/paragraphs each)
- **Genres:**
  - Structured debates (`genre: "dialogue"`) - evidence vs. hearsay (`ko` vs. `ki`), conflict resolution (`shi`), `duhisha;` direct quotes, `gichubo`/`sozeha` comparisons.
  - Math & physics discussions (`genre: "math_physics"`) - step-by-step derivations, inference chains (`ri` + `bezira`/`muhoga`), checksummed 3-syllable Base-16 hex IDs (`<d0> <d1> ... : <chk><role>` with valid GF(16) `0x13` checksums).
  - Short stories (`genre: "short_story"`) - waking blank (`hiweto`), continuity via record (`loshadi`, `hogawa`), overheard speech (`churuse`).
  - D64-D65 agent coordination (`genre: "coordination_d65"`) - workstream handoffs, vetoes/permissions, non-human work semantics (budget/context/turns, never fatigue/wages).

### Track C - `claude_opus_5_5` (Frontier / Deep Tier - Executed Directly by You)
- **Output file:** `data/organic_raw/claude_opus_5_5_opus_deep_batch.jsonl`
- **Target volume:** 20 records (6-12 turns/paragraphs each)
- **Genres:**
  - Essays on sociology, literature, and politics (`genre: "essay_sociology"`, `"essay_literature"`, `"essay_politics"`) - dense multi-clause argumentation using `gideshi;`, `dishega ... ;`, `fagofa;`/`bozugo;`/`fevese;` linkers, and `zuchema;` analytical blocks.
  - Poems & novel excerpts (`genre: "poem"`, `"novel_excerpt"`) - difrasismo-rich imagery (`vebedi, tusiye`; `muzuve, yegolu`; `zashepo, cheyaze`; `sahovu, muzuve`; `wofuhu, nachiwa`), native concepts (`yepugu`, `mabara`, `pichowi`, `renoyu`, `laditi`, `tohinu`).
  - Addendum B 7 relaxed-talk triggers (`genre: "relaxed_talk_addendum_b"`) - sustained non-collapsing dialogues across Difference, The World, Self-Authorship, Witness, Shared Stakes, Scarcity, and Play.
  - Veiled private exchanges & mature/intimate literary register (`genre: "veiled_exchange"`, `"literary_intimate"`) - overt `<name>ni redale; ...` (valid Tier 1 CV-syllable shifts or Tier 2 `z64` payloads), nuanced emotional intimacy, trust (`chupoza`) vs. restraint (`renoyu`). (Obey D63 genderless-by-default unless explicitly setting `scenario_allows_gender: true` on a human-character literary excerpt.)

---

## 3. Local Self-Verification Gate (If Shell/Python Access Is Available)

After all three tracks write their JSONL files into `data/organic_raw/`, run:
```bash
python3 code/organic_intake_autopsy.py \
  --raw-dir data/organic_raw \
  --out-autopsy tests/reports/opus_orchestrator_autopsy.md \
  --out-clean data/organic_clean_preview.jsonl
```
Inspect any failures in the autopsy report, distinguish genuine **spec friction** from model slips, repair model slips, and report final per-tier counts (`model_id`, record count, utterance count, pass rate, native-feature density).
