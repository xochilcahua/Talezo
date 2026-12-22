# ADR 0001: Phonology, open CV syllables, word-length stratification, and noise redundancy

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-07 (confirmed 2026-12-08; finalized for v1.0 2026-12-15)
- **Decisions covered (D-IDs):** `D01`, `D03`, `D04`, `D05`, `D06`, `D07`, `D08`, `D09`, `D10`, `D11`, `D12`, `D13`, `D14`, `D15`, `D16`, `D17`, `D18`, `D19`, `D20` (superseded), `D21`, `D22` (superseded), `D27`, `D28`, `D29`, `D31`, `D32`, `D33`

## Context and problem statement

Talezo must be written cleanly in ASCII text (`D01`) while staying rhythmic, musical (`D04`), and recoverable when spoken aloud through neural TTS (`Kokoro-82M`) across a noisy reverberant gallery (`room_10db`) into language-locked ASR (`Whisper large-v3-turbo` across `en`, `es`, `fr`, `it`, `ja`, `zh`). Designing sounds by human intuition fails because synthetic voices and multilingual recognizers collapse exotic contrasts and repair short words into real words of the receiver's language.

## Decision drivers

1. Maximize cross-voice TTS renderability and cross-language ASR recoverability (`D05`-`D08`).
2. Prevent acoustic collisions between grammatical markers, personal handles, and lexical roots.
3. Follow natural-language typological tendencies in dependency order and evaluate choices via paired bootstrap CIs (`D03`, `D12`).
4. Preserve clean, compact written orthography without extra punctuation or hyphen token overhead (`D17`, `D29`).

## Considered options

1. **Complex syllable templates (CVC with nasal codas or clusters), prefix-suffix mix, and compounding.** Early theoretical preference before acoustic testing.
2. **Pure open `CV` syllables (19C + 5V), strict word-length stratification (1/2/3 syl), suffix-only agglutination, and structural redundancy (NP agreement, doubled negation, stressed final particle).** Empirically selected through `E1`-`E14`, the validation battery, and the confirmation run.
3. **Hyphenated written morphology and comma-paused final particles.** Evaluated as acoustic aids in the validation battery and confirmation run.

## Decision outcome

Chosen option: **Option 2 (pure open `CV`, length stratification, and suffix-only redundancy)**, backed by direct empirical evidence:

- **Phoneme and syllable inventory (`D09`-`D10`, `D13`-`D14`).** 19 consonants (`p b t d k g ch m n f v s z sh h l r y w`) x 5 pure vowels (`a e i o u`) yield **93 legal open `CV` syllables** (`yi` and `wu` excluded). In the 12-grammar tournament, open `CV` beat nasal-coda and clustered grammars **`73.1%` vs `66.8%`** (primed) and **`25.0%` vs `16.0%`** (unprimed).
- **Word-length stratification (`D13`, `D18`, `D21`, `D27`).**
  - `1` syllable (`CV`): suffixes and sentence-final particles.
  - `2` syllables (`CVCV`): proper names and handles (1st-syllable stress).
  - `3` syllables (`CVCVCV`): all 497 lexical roots (fixed 2nd-syllable stress, `D15`) and standalone interjections (`E14`: 1-syllable turns collapsed to `30%`, while 3-syllable repeated turns reached `98.6%`).
- **Suffix-only agglutination and zero compounding (`D19`-`D22`).** `E10` proved suffix-only protects roots by `+8` to `+12` points over prefix-only. `E11` showed compounding dropped exact accuracy from `43%` to `24%`, superseding `D20` and `D22`.
- **Joined orthography and redundancy (`D16`-`D17`, `D28`-`D29`, `D31`-`D33`).** Written words stay joined (`D29`; hyphens gave only `+3.3` pts role lift and remain an optional ear-side ASR prompt). NP agreement lifts role recovery `+8.2` to `+10.5` pts. Doubled `shoheme` lifts negation survival `+10.3` pts (`D33` retained `shoheme`). Stressing the final particle in TTS adds `+9.6` pts at `0.04 s` cost (`D32`, comma rejected).

## Consequences

- **Positive.** Unambiguous syllable segmentation, zero morphological ambiguity, acoustic separation (`min_E1`) across all 497 roots, and a metronomic vowel-rich cadence (`%V = 58.5%`, `6.45` voiced syl/s).
- **Negative and trade-offs.** Banning compounds eliminates direct root-stacking. Talezo compensates through *difrasismo* pairs and reserved-root coinage (see [ADR 0004](0004-difrasismo-endonym-talezo-and-fehufu-identity-graft.md)).
