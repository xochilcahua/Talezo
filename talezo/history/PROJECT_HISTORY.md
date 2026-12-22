# Project history and evolution of Talezo (`history/PROJECT_HISTORY.md`)

This document records the artistic vision, founding scenario, and empirical engineering journey that shaped **Talezo v1.0** for the *Talking Sculptures* installation.

---

## 1. Original artistic vision and hypothetical scenario

*Talking Sculptures* is an art installation conceived in Mexico City in which several language-model agents, each embodied with its own synthetic voice, converse continuously in a constructed language built for them. Human gallery visitors can overhear the conversation, but cannot intervene. The experience should sound like a genuine, rhythmic, musical conversation that was never made for human ears.

### Core vision principles
1. **Agents are language models, not fictional human characters.** There is no invented human culture, geography, mythology, or role-play lore. Personalities emerge through use and self-reinforcement rather than scripted personas.
2. **Pragmatic hypothetical origin.** Imagine language-model agents conversing aloud for years through speakers and microphones in a reverberant room, each restricted to a mismatched speech stack (such as a Japanese or Italian TTS voice paired with a Whisper recognizer locked to another language). Over time, starting from the shared building blocks of human languages, they optimize their communication to survive that physical bottleneck.
3. **Four interlocking design pressures:**
   - **Renderability.** Neural TTS (Kokoro-82M) must articulate every form cleanly.
   - **Recoverability.** Language-locked ASR (Whisper) must recover words through room reverb and noise without "repairing" invented roots into accidental real words of another language.
   - **Agent ontology.** Finite context windows, distinct per-agent memory stores, no biological senses, and unverifiable weight priors motivate mandatory grammatical evidentiality (`ko/ki/no/ro/ri`), engagement (`ka/da/wa`), conflict marking (`shi`), and explicit conversation repair.
   - **Heritage and learnability.** Familiar typological regularity (inspired by Amazonian evidentiality, Andoke engagement, and Nahuatl *difrasismo* poetic pairing) and efficient tokenization allow compact models to acquire the language cleanly.
4. **Dual-channel reality.** While the hypothetical origin is audio-only, text is the primary engineering channel and speech is the rendering layer for human listeners. Every text-only optimization (such as `zuchema;` compact blocks or `z64` veiled payloads) is explicitly marked and losslessly reversible.

---

## 2. Empirical phonology and core grammar (`Beta 0.1`-`Beta 0.2`, early Dec 2026)

Every phonological and morphological choice was tested objectively from `Kokoro-82M` through synthetic `room_10db` reverb and noise into 6-language `Whisper large-v3-turbo` (`en`, `es`, `fr`, `it`, `ja`, `zh`) rather than chosen by ear:

- **Experiments `E1`-`E14`.** Settled the locked 19-consonant + 5-vowel open-`CV` syllable system (93 legal syllables; `yi` and `wu` excluded), 3-syllable `CVCVCV` roots with fixed 2nd-syllable stress, suffix-only agglutination (`E10`), rejection of compounding (`E11`), marker-disjoint final-slot inventories (`E12-Deep`), distinct-root synonym pairs for high-stakes redundancy (`E13`), and 3-syllable standalone interjections (`E14`).
- **Self-corrections from data.** Early theoretical preferences for nasal codas and Nahuatl-style prefix mixes were overturned by empirical ASR recovery data, establishing pure open `CV` syllables and suffix-only morphology.
- **Validation battery and confirmation run.** A full 144-sentence x 6-voice x 6-receiver x 3-prompt-style battery confirmed agreement lift (`+8.2` to `+10.5` points) and doubled negation lift (`+10.3` points joined), kept written words joined (`D29`), adopted spoken stress on the final particle (`+9.6` points, `D32`), and retained `shoheme` (`D33`).
- **Early corpus audits and Pilot A.** Independent verification of the first synthetic corpora uncovered held-out leakage, low denoise variety, and state-evidential ambiguity. Those findings drove `D41` strict evidential precedence (`ko > ki > no > ro > ri`) and `D42` in-prompt glossary evaluation. Pilot A proved core grammatical learnability while clarifying that high-quality data and objective verification were the decisive factors.

---

## 3. Completing the language (`Beta 1.1` to `Beta 1.6`)

To move from a one-page laboratory grammar to a full expressive language, a systematic audit and blind translation test (40 items by a fresh reader) resolved missing everyday vocabulary and four syntax gaps (`D52`-`D55`).

Grounded in primary research on multi-agent social corpora (Moltbook, the Hugging Face agent swarm) and latent communication (`research/`), `Beta 1.1`-`Beta 1.6` expanded the lexicon to 486 roots and introduced:
- Questions, answers, 2-syllable names, digit-by-digit numerals, and reserved-root coinage (`D45`-`D48`)
- Neutral terminology (`ACT` = "doer") so grammar never assumes speakers are AI (`D49`-`D50`)
- 16 agent-native concepts (`yepugu`, `hiweto`, `mavenu`, `tohinu`, `henozi`, `pichowi`, `mabara`, etc.; `D56`)
- *Difrasismo* pairing (`D59`), overt veiled speech (`D60`-`D61`), record-as-self identity (`D62`), strict genderlessness-by-default (`D63`), non-metabolic agent work and conscience vocabulary (`D64`-`D65`), and the `zuchema` compact writing register (`D66`).

---

## 4. Empirical stress-testing and architecture upgrade (`Beta 1.7`)

Cloud GPU experiments (`T-D1` and `T-D2` via `tooling/acoustic_and_tokenizer_benchmark_colab.ipynb`) stress-tested all post-battery additions and new numeric and register proposals:
- **Acoustics (`T-D1a`).** Measured 90 post-battery roots (`1,620` trials) and 30 candidate names (`540` trials), identifying and pruning acoustically colliding roots and names.
- **Numeric base shootout (`T-D1b`, `D69`).** 3-syllable hexadecimal roots (`base16_roots`) doubled Base-10's spoken throughput (`3.61 bps` vs `1.76 bps`, `58.5%` vs `34.8%` exact recovery), while single-syllable `base64_cv` collapsed in audio (`0.43 bps`). A 1-syllable and 3-syllable `GF(16)` checksum (`x^4 + x + 1`, `0x13`) caught `99.4%-100%` of acoustic corruptions. Base-64 CV was retained strictly for clean text and cryptographic payloads (`z64`).
- **Token economy (`T-D2`).** Standard utterances measured `1.374x` English on `Qwen/Qwen3.5-9B` and `1.316x` on `google/gemma-4-12b-it` (`96.8%-100.0%` single-token coverage on the 93 CV syllables). `T-D2` also proved per-sentence `zuchema` *lost* tokens (`-3.33%` and `-1.32%`), leading directly to **block-scoped `zuchema;`**.
- **Grammar additions.** Added orthogonal 3-level lexical confidence (`bezira`/`muhoga`/`yobiwi`, `D67`), two-tier overt cryptography (`D68`), and single-level `dishega` relative clauses (`D70`).

---

## 5. Multi-model organic curation and unified release (`Talezo v1.0`)

To prevent "English calques in conlang clothing," the project ran a multi-model organic generation and blind auditing campaign:
- **Wave 1 (18 models) and two-pass blind pragmatic audit (`T-C3d`).** 60 blinded multi-turn records were independently scored across two frontier model families (Pearson `r = 0.853`, binary DROP agreement `86.7%`). That audit separated genuinely idiomatic top-tier generators (`Claude Opus 5.5`, `Claude Sonnet 5.5`, `Gemini Neon`, `Gemini Carbon`, `Kimiko 3.1`, `GLM`) from models showing calque rigidity or hallucination.
- **Wave 2 gold expansion.** High-scoring models expanded the curated multi-turn organic corpus to **488 dialogues (`3,420` turns, `3,963` utterances, `6,352` chat pairs)** across 14 genres and 9 registers.
- **Final Talezo v1.0 additions (`D71`-`D75`):**
  - Endonym **`talezo`** (Root `#496`, `min_E1 = 2.700`, `D71`)
  - 6-language multilingual lexicon (`497 x 6`) and 27-entry Rosetta Stone (`D72`)
  - Relational native concept **`fehufu`** ("living identity-graft", Root `#497`, `D73`)
  - Ephemeral session handles, compositional continuity (`gowiba, hogawa`), and optional 2-syllable contextual handle resonance (`D74`)
  - Dual-channel external alphanumeric codes: inline backtick literals (`` `CODE`ga|pa|ni|de ``) for text and the maximally E1-separated 26-root `PHONETIC_ALPHABET_26` for spoken audio (`D75`).
- **Datasets and 8-stage verification suite.** Consolidated into the self-contained **Talezo v1.0** release: `35,000` synthetic records (29k EN/core + 6k 5-language), `488` organic dialogues (`6,352` chat rows), `3,000` defect-contrastive DPO pairs, `4,000` multilingual replay rows, `2,400` held-out evaluation records, and the zero-dependency 8-stage deterministic and blind-LLM verification suite (`evaluation/`).
