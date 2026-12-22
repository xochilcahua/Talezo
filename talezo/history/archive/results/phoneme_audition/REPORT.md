# Kokoro-82M Audition Lab Report

- **TTS Engine:** `hexgrad/Kokoro-82M` (direct phoneme mode via `KPipeline.infer`, seed `42`, 24 kHz)
- **Voice Panel (D06):** `af_heart, am_michael, ef_dora, ff_siwis, jf_alpha, if_sara`
- **Phoneme Recognizer:** `facebook/wav2vec2-lv-60-espeak-cv-ft` (16 kHz resampled)
- **Critical Empirical Finding:** Kokoro's stress markers (`ˈ`, `ˌ`) **must precede the vowel** (`pˈɑ`), not the syllable onset (`ˈpɑ`). Placing `ˈ` before a consonant causes Kokoro to hallucinate spurious leading vowels.

## Inventory Summary

| Category | Tier 1 (Rock-solid) | Tier 2 (Conditional) | Tier 3 (Drop) | Total |
|---|---:|---:|---:|---:|
| **Consonants** | 13 | 10 | 35 | 58 |
| **Vowels** | 3 | 6 | 22 | 31 |

---

## Consonants - Tier 1 (Rock-solid across voices)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| v | fricative | voiced labiodental fricative | 99.7 | 96.3 | 6 | z(4), ʔ(3), t(1) |
| n | nasal | voiced alveolar nasal | 99.1 | 96.3 | 6 | z(7), d(6), ʔ(3) |
| b | plosive | voiced bilabial plosive | 99.6 | 94.4 | 6 | z(4), d(4), ʔ(4) |
| m | nasal | voiced bilabial nasal | 99.2 | 94.4 | 6 | r(7), z(4), d(4) |
| z | fricative | voiced alveolar fricative | 99.6 | 90.7 | 6 | ʔ(4), s(2), ɹ(2) |
| k | plosive | voiceless velar plosive | 99.5 | 90.7 | 6 | z(4), l(4), j(3) |
| d | plosive | voiced alveolar plosive | 99.6 | 87.0 | 6 | t(4), z(3), ʁ(2) |
| ɡ | plosive | voiced velar plosive | 99.6 | 87.0 | 6 | k(5), s(5), z(4) |
| f | fricative | voiceless labiodental fricative | 99.6 | 87.0 | 6 | s(6), r(3), d(3) |
| l | lateral | voiced alveolar lateral approximant | 99.4 | 85.2 | 6 | z(11), ʔ(4), n(3) |
| s | fricative | voiceless alveolar fricative | 99.5 | 74.1 | 6 | z(5), ɕ(4), j(4) |
| t | plosive | voiceless alveolar plosive | 99.5 | 68.5 | 5 | d(7), ʦ(6), h(3) |
| j | approximant | voiced palatal approximant | 99.5 | 68.5 | 6 | z(5), <DROPPED>(4), d(4) |


## Consonants - Tier 2 (Conditional / Voice-dependent)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| p | plosive | voiceless bilabial plosive | 99.5 | 57.4 | 3 | b(16), z(4), t(3) |
| w | approximant | voiced labial-velar approximant | 99.5 | 55.6 | 4 | z(9), <DROPPED>(5), m(4) |
| ɹ | approximant | voiced alveolar approximant | 99.4 | 53.7 | 3 | z(11), v(4), r(4) |
| ʤ | affricate | voiced postalveolar affricate | 99.7 | 44.4 | 2 | ʨ(17), d(7), j(3) |
| r | trill_tap | voiced alveolar trill | 99.4 | 38.9 | 1 | ɹ(12), z(10), l(8) |
| ð | fricative | voiced dental fricative | 99.7 | 37.0 | 2 | d(27), z(9), s(5) |
| ŋ | nasal | voiced velar nasal | 99.1 | 37.0 | 1 | n(19), z(12), m(7) |
| ʦ | affricate | voiceless alveolar affricate | 99.6 | 35.2 | 1 | t(14), ʨ(9), s(7) |
| ʨ | affricate | voiceless alveolo-palatal affricate | 99.6 | 33.3 | 1 | ꭧ(10), t(10), ʧ(7) |
| x | fricative | voiceless velar fricative | 99.4 | 33.3 | 1 | h(6), d(5), ɕ(4) |


## Consonants - Tier 3 (Recommended Drops)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| ʃ | fricative | voiceless postalveolar fricative | 99.5 | 27.8 | 1 | ɕ(19), s(9), ʂ(8) |
| ʒ | fricative | voiced postalveolar fricative | 99.6 | 25.9 | 1 | ɕ(10), z(10), ʤ(8) |
| θ | fricative | voiceless dental fricative | 99.5 | 25.9 | 0 | s(28), t(8), ð(2) |
| ꭧ | affricate | voiceless retroflex affricate /ʈʂ/ | 99.5 | 25.9 | 0 | ʨ(20), t(12), j(4) |
| ɕ | fricative | voiceless alveolo-palatal fricative | 99.5 | 24.1 | 1 | s(12), ʃ(11), ʂ(8) |
| ʂ | fricative | voiceless retroflex fricative | 99.5 | 20.4 | 0 | ɕ(15), s(12), ʃ(11) |
| h | fricative | voiceless glottal fricative | 99.4 | 14.8 | 0 | x(16), l(6), ɕ(5) |
| ʧ | affricate | voiceless postalveolar affricate | 99.6 | 11.1 | 0 | ʨ(22), t(10), ꭧ(9) |
| ʁ | fricative | voiced uvular fricative | 99.3 | 7.4 | 0 | h(14), x(8), d(8) |
| ɾ | trill_tap | voiced alveolar tap | 99.4 | 5.6 | 0 | r(22), z(11), d(11) |
| ɲ | nasal | voiced palatal nasal | 99.2 | 5.6 | 0 | n(39), j(8), z(8) |
| ç | fricative | voiceless palatal fricative | 99.5 | 1.9 | 0 | ɕ(13), j(9), ʨ(6) |
| q | plosive | voiceless uvular plosive | 99.4 | 1.9 | 0 | k(17), ɕ(7), x(6) |
| ɟ | plosive | voiced palatal plosive | 99.7 | 0.0 | 0 | ʤ(25), ʨ(15), d(7) |
| ʥ | affricate | voiced alveolo-palatal affricate | 99.7 | 0.0 | 0 | ʤ(26), ʨ(16), z(5) |
| β | fricative | voiced bilabial fricative | 99.6 | 0.0 | 0 | v(30), b(19), z(8) |
| ɣ | fricative | voiced velar fricative | 99.6 | 0.0 | 0 | ɡ(29), k(10), z(9) |
| ʋ | approximant | voiced labiodental approximant | 99.6 | 0.0 | 0 | v(42), z(6), r(4) |
| ɥ | approximant | voiced labial-palatal approximant | 99.6 | 0.0 | 0 | v(8), j(7), l(7) |
| ʎ | lateral | voiced palatal lateral approximant | 99.6 | 0.0 | 0 | ʤ(12), l(11), j(9) |
| ʣ | affricate | voiced alveolar affricate | 99.6 | 0.0 | 0 | z(36), ʦ(8), ʔ(4) |
| ʈ | plosive | voiceless retroflex plosive | 99.5 | 0.0 | 0 | t(19), ꭧ(10), d(10) |
| ɖ | plosive | voiced retroflex plosive | 99.5 | 0.0 | 0 | d(32), r(5), s(4) |
| c | plosive | voiceless palatal plosive | 99.5 | 0.0 | 0 | ʨ(24), ꭧ(9), ʧ(4) |
| ʔ | plosive | glottal stop | 99.5 | 0.0 | 0 | t(29), d(8), ʨ(4) |
| ɽ | trill_tap | voiced retroflex flap | 99.5 | 0.0 | 0 | l(9), z(8), j(5) |
| T | trill_tap | Misaki US alveolar flap | 99.5 | 0.0 | 0 | d(32), t(18), r(3) |
| ɸ | fricative | voiceless bilabial fricative | 99.5 | 0.0 | 0 | f(34), v(6), d(6) |
| ʝ | fricative | voiced palatal fricative | 99.5 | 0.0 | 0 | ʤ(15), ʨ(8), d(8) |
| ɻ | approximant | voiced retroflex approximant | 99.5 | 0.0 | 0 | r(18), ɹ(9), l(8) |
| χ | fricative | voiceless uvular fricative | 99.4 | 0.0 | 0 | z(12), v(8), l(7) |
| S | special | Kokoro/Misaki capital S token | 99.4 | 0.0 | 0 | s(29), ɕ(7), ʦ(5) |
| ɰ | approximant | voiced velar approximant | 99.3 | 0.0 | 0 | j(12), z(8), s(7) |
| ɴ | nasal | voiced uvular nasal | 99.2 | 0.0 | 0 | n(47), z(9), j(4) |
| ɳ | nasal | voiced retroflex nasal | 99.1 | 0.0 | 0 | n(40), z(11), l(7) |


---

## Vowels - Tier 1 (Rock-solid across voices)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| I | diphthong | Misaki diphthong /aɪ/ | 99.1 | 79.6 | 5 | a(11), ə(1), ɨ(1) |
| W | diphthong | Misaki diphthong /aʊ/ | 99.1 | 70.4 | 4 | a(12), ɔ(2), O(1) |
| i | monophthong | close front unrounded | 99.1 | 66.7 | 4 | a(8), A(6), I(5) |


## Vowels - Tier 2 (Conditional / Voice-dependent)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| a | monophthong | open front unrounded | 99.0 | 61.1 | 3 | æ(7), ɑ(7), I(3) |
| u | monophthong | close back rounded | 99.2 | 53.7 | 4 | o(6), a(6), ɔ(5) |
| ɑ | monophthong | open back unrounded | 99.0 | 51.9 | 3 | a(17), ɔ(4), W(2) |
| A | diphthong | Misaki diphthong /eɪ/ | 99.3 | 40.7 | 1 | I(17), a(9), i(4) |
| e | monophthong | close-mid front unrounded | 99.4 | 38.9 | 2 | ɛ(8), I(7), A(6) |
| Y | diphthong | Misaki diphthong /ɔɪ/ | 99.5 | 29.6 | 1 | ɨ(12), o(9), ɔ(6) |


## Vowels - Tier 3 (Recommended Drops)
| symbol | subgroup | ipa_desc | renderability | recoverability | voices_ge_50 | top_confusions |
| --- | --- | --- | --- | --- | --- | --- |
| o | monophthong | close-mid back rounded | 99.4 | 27.8 | 1 | ɔ(13), ɑ(10), ɨ(3) |
| ɛ | monophthong | open-mid front unrounded | 99.1 | 27.8 | 1 | e(17), a(10), I(3) |
| ɔ | monophthong | open-mid back rounded | 99.3 | 18.5 | 0 | ɑ(28), o(6), W(5) |
| æ | monophthong | near-open front unrounded | 99.1 | 16.7 | 0 | a(24), e(8), ɑ(5) |
| O | diphthong | Misaki US diphthong /oʊ/ | 99.4 | 14.8 | 0 | W(27), ɔ(9), a(4) |
| y | monophthong | close front rounded | 99.2 | 14.8 | 0 | i(24), ɪ(6), e(6) |
| ɪ | monophthong | near-close front unrounded | 99.2 | 14.8 | 0 | i(19), e(15), ɛ(7) |
| ø | monophthong | close-mid front rounded | 99.3 | 5.6 | 0 | ɛ(9), e(7), ɑ(5) |
| ʌ | monophthong | open-mid back unrounded | 99.2 | 5.6 | 0 | a(30), ɑ(10), I(5) |
| ɜ | monophthong | open-mid central unrounded | 99.3 | 3.7 | 0 | a(13), ʌ(10), ɑ(7) |
| ɨ | monophthong | close central unrounded | 99.2 | 3.7 | 0 | i(9), u(8), e(7) |
| ʊ | monophthong | near-close back rounded | 99.4 | 1.9 | 0 | u(16), ɔ(10), o(10) |
| ɒ | monophthong | open back rounded | 99.5 | 0.0 | 0 | ɑ(23), ɔ(11), o(6) |
| Q | diphthong | Misaki UK diphthong /əʊ/ | 99.4 | 0.0 | 0 | W(26), O(11), a(8) |
| ɯ | monophthong | close back unrounded | 99.3 | 0.0 | 0 | u(21), e(8), ɛ(5) |
| ɤ | monophthong | close-mid back unrounded | 99.3 | 0.0 | 0 | a(18), W(5), I(5) |
| ɚ | monophthong | r-colored mid central | 99.3 | 0.0 | 0 | ɑ(20), a(9), ɜ(5) |
| œ | monophthong | open-mid front rounded | 99.3 | 0.0 | 0 | a(16), e(9), ʌ(7) |
| ɐ | monophthong | near-open central | 99.3 | 0.0 | 0 | a(12), ɛ(8), ɜ(7) |
| ᵊ | reduced | Misaki muted schwa | 99.3 | 0.0 | 0 | e(9), a(9), i(8) |
| ᵻ | reduced | Misaki reduced centralized i/schwa | 99.3 | 0.0 | 0 | e(20), i(14), ɛ(9) |
| ə | monophthong | mid central (schwa) | 99.2 | 0.0 | 0 | a(15), ɑ(8), e(7) |


---

## Prosody, Length, Modifiers & Punctuation Probes
| subgroup | symbol | ipa_desc | mean_dur_s | mean_silence | mean_f0_hz | mean_f0_slope |
| --- | --- | --- | --- | --- | --- | --- |
| length | length_long_a | Long vowel: pˈɑːtɑ | 1.954 | 0.416 | 210.25 | -81.25 |
| length | length_long_i | Long vowel: pˈiːti | 1.925 | 0.406 | 213.15 | -94.617 |
| length | length_short_a | Short vowel: pˈɑtɑ | 1.946 | 0.434 | 210.317 | -80.983 |
| length | length_short_i | Short vowel: pˈiti | 1.838 | 0.434 | 211.817 | -104.667 |
| modifier | mod_aspirated_p | Aspirated stop: pʰ vs p | 2.438 | 0.441 | 207.283 | -51.217 |
| modifier | mod_labial_u | Compressed/labialized: ɯᵝ | 1.963 | 0.419 | 213.217 | -80.45 |
| modifier | mod_nasal_a | Nasalized vowel: ɑ̃ | 2.029 | 0.409 | 207.867 | -78.2 |
| modifier | mod_palatal_n | Palatalized: nʲ / tʲ | 2.275 | 0.395 | 208.65 | -48.567 |
| pitch | pitch_downstep | Downstep arrow ↓ | 1.696 | 0.488 | 211.917 | -100.333 |
| pitch | pitch_falling | Falling arrow ↘ | 1.721 | 0.498 | 209.767 | -112.183 |
| pitch | pitch_level | Level arrow → | 1.75 | 0.496 | 210.8 | -91.7 |
| pitch | pitch_mixed | Alternating pitch ↗ ↘ → ↓ | 2.433 | 0.418 | 206.65 | -47.217 |
| pitch | pitch_rising | Rising arrow ↗ | 1.692 | 0.489 | 210.033 | -96.7 |
| punctuation | punct_comma | Comma pauses | 2.258 | 0.416 | 208.25 | -61.183 |
| punctuation | punct_ellipsis | Ellipsis pauses | 2.225 | 0.408 | 209.383 | -67.1 |
| punctuation | punct_emdash | Em-dash pauses | 2.254 | 0.406 | 208.7 | -62.117 |
| punctuation | punct_exclaim | Exclamation intonation ! | 2.225 | 0.423 | 207.967 | -65.65 |
| punctuation | punct_question | Question intonation ? | 2.25 | 0.43 | 207.933 | -59.65 |
| punctuation | punct_semicolon | Semicolon pauses | 2.308 | 0.408 | 207.733 | -54.667 |
| punctuation | punct_space | Space only | 2.038 | 0.425 | 209.383 | -77.8 |
| stress | stress_final | Final stress: pɑtɑkˈɑ | 1.933 | 0.482 | 209.967 | -80.933 |
| stress | stress_initial | Initial stress: pˈɑtɑkɑ | 1.9 | 0.481 | 209.033 | -80.767 |
| stress | stress_medial | Medial stress: pɑtˈɑkɑ | 1.908 | 0.49 | 210.2 | -77.4 |
| stress | stress_secondary | Secondary + primary: pˌɑtɑkˈɑmɑ | 2.188 | 0.453 | 207.233 | -68.467 |


---

## Plots
- `plots/consonants_ranked.png`
- `plots/vowels_ranked.png`
- `plots/prosody_probes.png`
