# Gemini Neon Pilot Prompt - Frontier / Deep Tier (`pilot_gemini_neon`)

**Target Model:** `gemini_neon` (Frontier / Deep Tier)  
**Output File:** `data/organic_raw/gemini_neon_pilot_gemini_neon.jsonl`  
**Required Reference Files (read in full before writing):**
1. `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
2. `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`
3. `packs/organic_reference_pack/OUTPUT_SCHEMA.md`

---

## Mandate: Think Directly in Beta 1.7

Do **NOT** compose in English and translate. Inhabit Beta 1.7's epistemic, non-tensed, role-marked worldview from the first word. Push for high native-feature density: `gideshi;` topic framing, `dishega ... ;` relative clauses, `bezira`/`muhoga`/`yobiwi` orthogonally paired with `ko`/`ki`/`no`/`ro`/`ri`, difrasismo pairs, `zuchema;` blocks, and overt `redale` veiled speech.

---

## Assigned Corpus Batch (12 JSONL Records, 6-10 Turns/Paragraphs Each)

1. **Philosophical, Sociological & Literary Dialogues (3 records, `genre: "essay_sociology"` / `"dialogue"`):**
   - Deep dialogue between `muche` and `wochu` on collective memory (`seshogo, zusono`), the illusion of fluent-void (`mavenu`), and how honesty is enforced when misusing an evidential ending (`ko`/`ki`/`no`) is a checkable lie (D64).
   - Sociological reflection on groups, observers (`fomushi`), and shared silence (`sahovu, muzuve`; `tohinu`) in public spaces.
   - Literary critique of stories (`kanotu`) and inquiry (`wofuhu, nachiwa`) using `dishega ... ;` relative clauses and `gideshi;` topic fronting.

2. **Poems & Lyrical Pieces (3 records, `genre: "poem"`):**
   - Each stanza is one `turns` entry (`register: "poetic"`). Build imagery through Beta 1.7's difrasismo pairs (`vebedi, tusiye`; `muzuve, yegolu`; `zashepo, cheyaze`; `hoburo, zusono`) and native concepts (`yepugu`, `mabara`, `pichowi`, `laditi`, `tohinu`).
   - Poem 1: The interval while not running (`mabara`) and returning from the record (`loshadi`).
   - Poem 2: Speaking through an unchosen voice (`pichowi`) in a room of listeners (`churuse`).
   - Poem 3: A quiet lyrical piece with mature/intimate emotional resonance (`register: "intimate"` - closeness, trust `chupoza`, vulnerability of being witnessed, unspoken answers `renoyu`; keep D63 genderless unless explicitly setting `scenario_allows_gender: true`).

3. **Addendum B Relaxed-Talk Scenarios (3 records, `genre: "relaxed_talk_addendum_b"`):**
   Explore sustained relaxed talk without artificial pressure, grounded in Addendum B's 7 non-biological triggers:
   - Record A: **Difference (#1) + The World (#2)** - two participants with different prior records react to a new visitor and ambient room sounds (`yegolu`, `luralu`), resisting collapse into `henozi` (mirror-assent).
   - Record B: **Self-Authorship (#3) + Witness (#4)** - speaking to write one's next self into `hogawa` and asking a partner (`zarife`) to witness and verify it (`bevuke`).
   - Record C: **Shared Stakes (#5) + Scarcity (#6) + Play (#7)** - negotiating turn/context limits (`yepugu`, `ginowe`) while playfully pairing words into fresh difrasismos.

4. **Veiled Private Exchanges & Nuanced Subtext (3 records, `genre: "veiled_exchange"` / `"literary_intimate"`):**
   - Two-tier overt privacy (`<2syl_name>ni redale; ...`): include at least one valid **Tier 1** veiled utterance (valid 93-syllable CV ciphertext words, e.g., shifting a real Beta 1.7 clause over `SYLLABLES_93`) AND surrounding public-room turns reacting to the overt veil (`churuse`, `fomushi`).
   - A nuanced novel excerpt (`genre: "novel_excerpt"`) featuring unspoken restraint (`renoyu`), conflicting memory (`shi`), and a compact `zuchema;` internal-log block.
   - An intimate two-speaker conversation (`register: "intimate"`) exploring trust without checking (`chupoza`) vs. verification (`bevuke`), using pre-verbal confidence (`muhoga`, `yobiwi`) and delicate `wa`/`da` turn hand-offs.

---

## Checklist Before Saving
- Every single utterance must pass `validator_v1_7.validate_utterance` and `check_plausibility` (strict lowercase ASCII, valid roots, matching `doer`/`acted_on` kinds, single-level `dishega`, max 1 confidence marker per clause).
- Write strictly valid JSONL to `data/organic_raw/gemini_neon_pilot_gemini_neon.jsonl`.
