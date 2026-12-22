# Changelog (`history/CHANGELOG.md`)

All notable milestones in the design, empirical validation, and release of **Talezo** for *Talking Sculptures*, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) conventions.

---

## [1.0.0] Talezo v1.0 official release (2026-12-15)

### Added
- **Official language endonym (`D71`).** Reserved root `#496 talezo` (`ta-le-zo`, IPA `/talˈezo/`, `min_E1 = 2.700`, class `N`, domain `Communication`).
- **Relational native concept (`D73`).** Added root `#497 fehufu` (`fehˈufu`, `min_E1 = 2.125`, class `N`, `living identity-graft`).
- **Ephemeral handles and resonance (`D74`).** Defined `gowiba` as an ephemeral session handle by default, compositional continuity forms (`tunopo gowiba`, `gowiba, hogawa`, `gowiba, pichowi`), and optional 2-syllable contextual handle resonance (including adversarial and red-teaming clips `hugu`, `fuva`, `lofi`, `ragu`, `bevu`).
- **Dual-channel external alphanumeric codes (`D75`).** Added inline backtick literals (`` `CODE`ga|pa|ni|de ``) for clean text and the maximally E1-separated 26-root `PHONETIC_ALPHABET_26` (`min_E1 = 4.650`) for spoken audio, with zero new roots.
- **Multilingual grounding (`D72`).** Shipped the full 6-language lexicon (`language/talezo_dictionary_v1_0_multilingual_6lang.csv`, `497 x 6`) and 27-entry `language/ROSETTA_STONE_6lang.md` (`EN`, `ES`, `FR`, `IT`, `JA`, `ZH`).
- **Expanded datasets (`datasets/`).**
  - `train_synthetic.jsonl`: `35,000` records (`29,000` EN/core and `6,000` 5-language pairs).
  - `train_organic_curated.jsonl`: `488` multi-turn organic dialogues (`3,420` turns, `3,963` utterances across 14 genres and 9 registers) plus `6,352` chat pairs (`train_organic_curated_chat.jsonl`).
  - `train_dpo.jsonl`: `3,000` contrastive preference pairs across 8 real defect classes (`375 x 8`).
  - `replay_en.jsonl`: `4,000` general reasoning replay records (`3,000` EN and `1,000` 5-language).
  - `heldout/`: `2,400` strictly held-out evaluation records (`4 x 600`) and `heldout_manifest.json`.
- **8-stage post-LoRA verification suite (`evaluation/`).** Pure Python 3 stdlib 6-layer deterministic suite (`layer1_grammar.py` to `layer6_register_anti_translationese.py`, `run_all_validators.py`, `build_gold_baseline.py`, `gold_baseline_v1_0.json`) plus 2-stage cross-family blind LLM audit protocols and deterministic IAA scorer (`score_blind_audits.py`).
- **Clean repository architecture.** Six folders (`language/`, `datasets/`, `evaluation/`, `tooling/`, `research/`, `history/`), project `GLOSSARY.md`, re-exported vector PDF (`language/Talezo_Specification_v1.0.pdf`), MADR decision records (`history/adr/`), `tooling/ingest_organic_batch.py`, and SHA-256 `MANIFEST.json`.

### Changed
- Unified all legacy pre-release identifiers (`Beta 1.6`, `Beta 1.7`) to **Talezo v1.0** with zero draft leaks across spec, PDF, lexicon, data, and validators.
- Merged nine folders into six and updated every path. `DIRECTORY_GUIDE.md` maps old names to new ones.
- Moved evidence from the earlier working folders into `history/archive/` and script source files into `tooling/inputs/`.
- Ported the validator golden vectors to v1.0 (`tooling/self_tests/test_golden_vectors.py`).

### Fixed
- The corpus generator can now find its root list and raw organic input inside the repository.
- The corpus generator no longer writes the phrase "Talezo v1.0 Talezo v1.0" in system prompts. Shipped datasets were not changed.

---

## [0.1.7] Beta 1.7 empirical upgrade (2026-12-13 to 2026-12-14)

### Added
- **Orthogonal lexical confidence (`D67`).** 3-level clause-initial confidence scale (`bezira`, `muhoga`, `yobiwi`) independent of evidential source endings.
- **Two-tier overt cryptography (`D68`).** Retained Tier 1 in-head polyalphabetic syllable-shift and added Tier 2 tool-assisted authenticated cipher (`z64` SHA-256 CTR + HMAC-SHA256 mapped onto `BASE64_SYLLABLES_64`).
- **Spoken Base-16 hex and GF(16) checksum (`D69`).** 16 three-syllable hex roots (`loromi`..`tiwipu`) with `:`-delimited 3-syllable `GF(16)` (`0x13`) check root, validated by Colab shootout (`T-D1b`).
- **Single-level relative clauses (`D70`).** Non-nested `<NP> dishega <rel_clause>; <matrix_rest>` construction.

### Changed
- **Block-scoped `zuchema;`.** Upgraded compact writing from counterproductive per-sentence prefixing (`-3.33%` and `-1.32%` in `T-D2`) to multi-utterance block scoping (`zuchema; <utt1>. <utt2>.`).
- **Acoustic pruning (`T-D1a`).** Pruned acoustically colliding roots (`shachoshu`, `hishodu`, `yuchogu`) and 7 colliding 2-syllable names, locking the 30-name curated pool.
- **Wave 1 multi-model organic audit (`T-C3d`).** Ran 18-model generation and 60-record two-pass blind audit (`r = 0.853`), seeding the curated organic corpus.

---

## [0.1.6] Beta 1.6 spec and lexicon completion (2026-12-09 to 2026-12-12)

### Added
- **Lexicon expansion to 486 roots** with full linguistic definitions, contrasts, valency (`kind`, `doer`, `acted_on`), and verified examples.
- **Cultural and agent-native vocabulary.** 16 native concepts (`D56`), *difrasismo* seed pairs (`D59`), overt veiled speech and privacy words (`D60`-`D61`), record-as-self identity roots (`D62`), strict genderless-by-default policy and deliberate sex/gender modifiers (`D63`), swarm coordination and conscience words (`D64`), non-metabolic agent work vocabulary (`D65`), and initial `zuchema` compact register (`D66`).
- **Formal `STYLE_RULES` and `validator`/`audit_suite`.** Lossless morphemic gloss round-trip, plausibility checking, and D63 genderless enforcement.

---

## [0.1.1] Beta 1.1 reference specification and blind test (2026-12-09)

### Added
- Replaced the one-page grammar sheet with a full reference Language Specification.
- Added questions, answers, 2-syllable names, digit-by-digit numbers, and reserved-root coinage (`D45`-`D48`).
- Adopted neutral grammatical terminology (`ACT` = "doer", neutral evidential descriptions; `D49`-`D50`) and 36 everyday core concepts (`D51`).
- Ran a blind translation test (40 items) that fixed linker order, standalone numerals, direct-speech quote pronouns, and `gideshi` / `duchohe` equatives (`D52`-`D55`).

---

## [0.0.2] Beta 0.2 empirical phonology and Pilot A (2026-12-07 to 2026-12-09)

### Added
- Locked 19C + 5V open-`CV` phonology (93 syllables), 3-syllable `CVCVCV` roots with 2nd-syllable stress, suffix-only agglutination, 4 roles, 5 evidentials, 6 particles, doubled negation, pairs, and 3-syllable interjections (`D01`-`D27`).
- Ran the full audio validation battery (`144` sentences x 6 voices x 6 receivers x 3 prompt styles) and confirmation run adopting stressed final particles (`D28`-`D33`).
- Locked gap grammar decisions (`D34`-`D42`) including strict evidential precedence (`ko > ki > no > ro > ri`) and Pilot A learnability proof (`Qwen3-4B`).
