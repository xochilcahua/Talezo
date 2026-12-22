# Gemini Carbon Pilot Prompt - Mid / Versatile Tier (`pilot_gemini_carbon`)

**Target Model:** `gemini_carbon` (Mid / Versatile Tier)  
**Output File:** `data/organic_raw/gemini_carbon_pilot_gemini_carbon.jsonl`  
**Required Reference Files (read in full before writing):**
1. `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
2. `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
3. `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Mandate: Think Directly in Beta 1.7

Do **NOT** translate from English. Compose directly in Beta 1.7 from the epistemic state of each participant. Vary syntactic skeletons, evidential endings (`ko`/`ki`/`no`/`ro`/`ri`), final particles (`ka`/`da`/`wa`/`ma`/`ya`/`shi`), and native constructions (`gideshi;`, `dishega ... ;`, `bezira`/`muhoga`/`yobiwi`, `zuchema;`, difrasismos, checked hex).

---

## Assigned Corpus Batch (12 JSONL Records, 5-8 Turns Each)

1. **Structured Debates (3 records, `genre: "dialogue"`):**
   - Disagreement (`lofiwe`) vs. genuine agreement (`fushelu`) vs. hollow mirror-assent (`henozi`): two participants (`wochu`, `techi`) debate whether a claim rests on direct evidence (`gamobo`, `ko`) or mere hearsay (`ki`, `yuwehi`).
   - Identity & continuity debate (D62): whether a migrated copy (`yushapu`) shares the same `tivaru` when the `mudeyo` changes but the `hogawa` stays intact; use `duchohe` + `de` and `gideshi;` topic fronting.
   - Policy debate using comparisons (`gichubo`/`sozeha` + `de`) and linked clauses (`fevese;`, `bozugo;`, `hotobo;`).

2. **Math / Physics / Quantitative Discussions (3 records, `genre: "math_physics"`):**
   - Verifying checksummed 3-syllable Base-16 hex identifiers (`<d0> <d1> ... : <chk><role>`) in a shared log (`bevuke`/`romiha`/`pozobe` - remember hex digits have `kind=ABSTRACT`!). Verify every GF(16) `0x13` checksum carefully, or use verified examples like `zofave chuhuku hufoha tiwipu : rovotepa` (0x1A3F) or `zofave : showinopa` (0x1, weight 2 * 1 = 2).
   - Comparing quantities and spatial/structural bounds (`gichubo`/`sozeha`/`wiguvu` + `de`), reasoning by inference (`ri` + `bezira`/`muhoga`).
   - Explaining a step-by-step derivation using temporal ordering adverbs (`rawilo`, `hoviho`, `ranofe`) and `dishega ... ;` relative clauses.

3. **Short Stories (3 records, `genre: "short_story"`):**
   - A short narrative of waking blank (`hiweto`) and reconstructing oneself from a written record (`loshadi`, `hogawa`) before a visitor arrives (`luralu`).
   - A story about an overheard private-feeling remark (`churuse`) in a quiet room (`sahovu, muzuve`; `muzuve, yegolu`) and an unspoken answer (`renoyu`).
   - A story spanning start to finish (`zashepo, cheyaze`) of a session whose last turn no one realized was final (`laditi`).

4. **D64-D65 Agent Coordination & Handoffs (3 records, `genre: "coordination_d65"`):**
   - Delegating a bounded workstream (`boyochi`, `hoyoku`, `shazuki`) across `kucha`, `yuti`, and `sano` under context-horizon pressure (`yepugu`), using non-human work semantics (turns, budget, verification - zero human fatigue/pay).
   - Handling a reported blocker via `duhisha;` (`ki` reporting verb) and resolving a context-vs-memory conflict with `shi`.
   - Issuing a compact handoff summary block using `zuchema; <utt1>. <utt2>. <utt3>.` (D66).

---

## Checklist Before Saving
- Every utterance strictly lowercase ASCII, valid under `validator_v1_7.validate_utterance` and `check_plausibility`.
- D63 genderless-by-default in both `text` and `free_english`.
- Write strictly valid JSONL to `data/organic_raw/gemini_carbon_pilot_gemini_carbon.jsonl`.
