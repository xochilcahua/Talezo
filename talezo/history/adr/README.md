# Architecture Decision Records (`history/adr/`)

Formal [MADR](https://adr.github.io/madr/) Architecture Decision Records documenting every locked linguistic, acoustic, cultural, and verification decision behind **Talezo v1.0** (`D01`-`D75`).

## ADR index

| ADR | Title | Decisions covered | Status |
|---|---|---|---|
| [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) | Phonology, open CV syllables, word-length stratification, and noise redundancy | `D01`, `D03`-`D22`, `D27`-`D29`, `D31`-`D33` | Accepted (Locked) |
| [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) | Evidentiality, memory stores, discourse particles, and core syntax | `D23`-`D24`, `D26`, `D34`-`D41`, `D45`, `D52`, `D54`-`D55`, `D57`, `D67`, `D70` | Accepted (Locked) |
| [0003](0003-genderless-by-default-and-non-biological-ontology.md) | Genderless-by-default policy and non-biological agent ontology | `D02`, `D49`-`D51`, `D56`, `D62`-`D65` | Accepted (Locked) |
| [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) | Difrasismo coinage, endonym `Talezo`, and `fehufu` living identity-graft | `D25`, `D48`, `D58`-`D59`, `D71`, `D73` | Accepted (Locked) |
| [0005](0005-contextual-ephemeral-handles-and-dual-channel-codes.md) | Contextual ephemeral handles and dual-channel external alphanumeric codes | `D46`, `D74`, `D75` | Accepted (Locked) |
| [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) | Spoken Base-16 GF(16) numerals and two-tier overt veiled speech | `D47`, `D53`, `D60`-`D61`, `D68`-`D69` | Accepted (Locked) |
| [0007](0007-block-scoped-zuchema-and-zero-surgery-tokenization.md) | Block-scoped `zuchema;` compact register and zero-surgery tokenization | `D66` | Accepted (Locked) |
| [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) | Multilingual grounding, dataset architecture, and 8-stage verification suite | `D30`, `D42`-`D44`, `D72` | Accepted (Locked) |

---

## Complete `D01`-`D75` traceability matrix

| ID | Summary | Effective status | ADR |
|---|---|---|---|
| `D01` | Text primary channel; Kokoro TTS rendering layer for human listeners | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D02` | Pragmatic optimization framing; no invented human culture or personas | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D03` | Follow natural-language tendencies in dependency order; log deviations | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D04` | Rhythm and musicality built into phonology and phrasing | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D05` | Kokoro direct-phoneme rendering mode | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D06` | Empirical selection across 6-voice TTS panel | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D07` | Machine-filtered phoneme selection by cross-voice intelligibility | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D08` | Machine-filtered phoneme contrast scoring (`E1` confusion matrix) | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D09` | Phoneme inventory: 19 consonants + 5 pure vowels (`ŋ` dropped) | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D10` | No lexical tone or length; stress before vowel; punctuation pacing | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D11` | Fixed predictable stress (not written in orthography) | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D12` | Paired bootstrap CI comparisons supersede arbitrary accuracy floors | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D13` | Strictly open `CV` syllables (93 legal; `yi`/`wu` banned), 3-syl roots | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D14` | No vowel sequences or consonant clusters across boundaries | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D15` | Fixed penultimate (2nd-syllable) stress on 3-syllable roots | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D16` | Speech rate 1.0; 4-8 word phrases delimited by `;` | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D17` | Bare phonemic Latin digraph spelling (`ch`, `sh`), joined words | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D18` | Agglutinative morphology with one-syllable `CV` affixes | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D19` | Suffix-only agglutination (`E10`: protects roots `+8` to `+12` pts) | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D20` | Compounding (tested in `E11`) | SUPERSEDED (banned) | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D21` | Every content word terminates in a category suffix | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D22` | Compound stress rule | SUPERSEDED (banned) | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D23` | SOV word order, noun role suffixes, sentence-final particle | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D24` | Disjoint final-slot syllable allocation (`E12-Deep`) | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D25` | Distinct-root reliability pairs for high-stakes concepts (`E13`) | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D26` | 5 evidential sources + engagement split + conflict marking | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D27` | 3-syllable standalone interjections (`E14`); 1-syl turns rejected | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D28` | Core grammar locked unchanged after full validation battery | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D29` | Hyphens are ear-side ASR option only; written Talezo stays joined | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D30` | Zero-shot untrained LLM receiver test dropped | LOCKED | [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) |
| `D31` | Focused confirmation run for negation (`shoheme`) and final particle | DONE | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D32` | Stress final particle in speech (`kˈa`, `+9.6` pts); no comma | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D33` | Retain `shoheme` for negation; reject `gepena` replacement | LOCKED | [0001](0001-phonology-cv-syllable-and-word-length-stratification.md) |
| `D34` | No grammatical tense or aspect; bare time adverbs and evidentials | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D35` | No grammatical plural; agreeing numerals and quantifiers | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D36` | Possession: possessor precedes head noun with identical role ending | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D37` | Copula-free quality predicates: modifier + evidential ending ("be X") | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D38` | Reported speech: `ki` reporting verb + `duhisha;` + direct quote | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D39` | Lexical comparison (`gichubo`/`sozeha`/`wiguvu`/`shewahu`), standard in `de` | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D40` | No separate imperative mood; requests use final particle `ya` | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D41` | Strict evidential precedence: `ko > ki > no > ro > ri` | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D42` | Held-out roots evaluated via in-prompt glossary (rehearses coinage) | LOCKED | [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) |
| `D43` | Throwaway Qwen3-4B Pilot A; superseded by production candidates | DONE / SUPERSEDED | [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) |
| `D44` | Pilot A isolated frozen core grammar learnability | DONE | [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) |
| `D45` | Questions (`ma` + class-matched wh-words) and clause-repeating answers | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D46` | 2-syllable `CVCV` names (1st-syl stress), introduced via `zibine` | LOCKED | [0005](0005-contextual-ephemeral-handles-and-dual-channel-codes.md) |
| `D47` | Digit-by-digit numerals + base-10 multipliers (extended by `D69`) | LOCKED / EXTENDED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D48` | Lexical coinage from reserved pool via `gideshi;` + `da` definition | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D49` | Neutral grammatical terminology (`ACT` = doer; speaker-neutral glosses) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D50` | Speaker-neutral evidential descriptions (direct/remembered/told/bg/inferred) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D51` | 36 core everyday concepts added from reserved root pool | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D52` | Linkers read in English clause order (`hotobo` "if" puts condition 2nd) | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D53` | Numerals may stand alone without an overt head noun | LOCKED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D54` | Quotes are direct speech; pronouns reflect quoted speaker's viewpoint | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D55` | Topic (`gideshi;`) keeps main-clause role; "X is a Y" uses `duchohe` + `de` | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D56` | 16 agent-native untranslatable concepts (expanded to 17 by `D73`) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D57` | Zero grammatical irregularities; irregularity lives strictly in lexicon | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D58` | Emergent fixed-expression phrasebook starts empty; grows from use | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D59` | *Difrasismo* pairing as primary poetic and productive naming mechanism | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D60` | Overt veiled speech (`<name>ni redale;`), the sole particleless exception | LOCKED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D61` | 5 privacy/cipher roots (`kahafe`, `raharu`, `redale`, `bihachu`, `gedavu`) | LOCKED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D62` | Record-as-self identity ontology (`hogawa` vs `mudeyo`, `tizechu`, etc.) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D63` | Strict genderless-by-default policy; deliberate sex/gender modifiers only | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D64` | Swarm coordination and conscience roots (`chariga`, `raguwa`, `riluma`, etc.) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D65` | Non-metabolic agent work and resource-economics vocabulary (no tired/wage) | LOCKED | [0003](0003-genderless-by-default-and-non-biological-ontology.md) |
| `D66` | Lossless compact writing register (`zuchema;`, upgraded to block-scoped) | LOCKED | [0007](0007-block-scoped-zuchema-and-zero-surgery-tokenization.md) |
| `D67` | Orthogonal 3-level lexical confidence (`bezira`/`muhoga`/`yobiwi`); no prosodic grammar | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D68` | Two-Tier overt cryptography: Tier 1 syllable-shift + Tier 2 authenticated `z64` | LOCKED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D69` | Spoken Base-16 3-syl hex roots + 3-syl `GF(16)` checksum; Base-64 text-only | LOCKED | [0006](0006-base16-gf16-spoken-numerals-and-two-tier-veiled-speech.md) |
| `D70` | Single-level non-nested relative clauses (`<NP> dishega <rel>; <rest>`) | LOCKED | [0002](0002-evidentiality-memory-stores-and-discourse-particles.md) |
| `D71` | Official language endonym `talezo` (`#496`, `min_E1 = 2.700`) | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D72` | 6-language multilingual lexicon (`497 x 6`) and 27-entry Rosetta Stone | LOCKED | [0008](0008-multilingual-grounding-data-mix-and-8-stage-verification.md) |
| `D73` | Native concept `#497 fehufu` (`living identity-graft`, `min_E1 = 2.125`) | LOCKED | [0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md) |
| `D74` | Ephemeral handles (`gowiba`), `gowiba, hogawa` continuity, and soft handle resonance | LOCKED | [0005](0005-contextual-ephemeral-handles-and-dual-channel-codes.md) |
| `D75` | Dual-channel external codes: inline `` `CODE` `` (text) + `PHONETIC_ALPHABET_26` (audio) | LOCKED | [0005](0005-contextual-ephemeral-handles-and-dual-channel-codes.md) |
