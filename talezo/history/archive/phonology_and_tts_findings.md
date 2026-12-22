# Project Handoff (Stage 2 Complete): Kokoro-82M Audition Lab & Locked Phonology

**Project:** Constructed Language (Conlang) for Autonomous LLM Agents  
**Status:** Roadmap Step 1 (Purpose) & Step 2 (Phonology + Audition Lab) **DONE**. Ready for **Step 3: Phonotactics** (syllable shapes, clusters, pauses, rhythm) and the parallel LLM tokenizer probe.

---

## 1. Verified Kokoro-82M Technical Findings (from Actual Model Files)

Verified directly against `hexgrad/Kokoro-82M/raw/main/config.json`, `kokoro==0.9.4`, `misaki==0.9.4`, and full-precision `kokoro-v1_0.pth` (327 MB, float32, **not** quantized):

- **Direct phoneme input (G2P bypass):** Confirmed via `KPipeline.generate_from_tokens(tokens=phoneme_str, voice=...)` or `KPipeline.infer(model, phoneme_str, voice_pack, speed=1.0)`. Calling `KModel` + `KPipeline.infer` directly avoids loading spaCy or language-specific G2P frontends.
- **Context / token limit:** `plbert.max_position_embeddings = 512` → **510 usable phoneme characters per pass** (BOS/EOS take 2). Best quality is ~100-200 tokens; very short strings (<10-20 tokens) risk clipping.
- **Voices:** 54 voices across 9 languages (`a` US English, `b` UK English, `j` Japanese, `z` Mandarin, `e` Spanish, `f` French, `h` Hindi, `i` Italian, `p` Brazilian Portuguese).
- **Vocabulary size:** `n_token = 178` with **114 active tokens** (IDs `1`-`177`; `0` is pad).
- **Critical ASCII trap:** ASCII `g` (`U+0067`) is **NOT** in Kokoro's vocab - only IPA `ɡ` (`U+0261`).
- **Critical stress-placement quirk (discovered empirically):** Stress markers (`ˈ`, `ˌ`) **MUST precede the vowel** (`pˈa`, `mˈan`), **NOT** the syllable onset (`ˈpa`). Placing `ˈ` before a consonant causes Kokoro to hallucinate spurious leading vowels (e.g., `j ø p ɑ` instead of `p ɑ`).
- **Sample rate & speed:** Outputs 24 kHz audio; runs deterministically on CPU at ~7.2 clips/sec (~4 minutes for 1,746 clips on Apple Silicon).

### Complete Verified Kokoro-82M Vocabulary (114 Active Tokens)

| Category | Count | Exact Symbols in `config.json` |
|---|---:|---|
| **Standard IPA monophthongs** | 23 | `i` `y` `ɨ` `ɯ` `u` `ɪ` `ʊ` `e` `ø` `ɤ` `o` `ə` `ɚ` `ɛ` `œ` `ɜ` `ʌ` `ɔ` `æ` `ɐ` `a` `ɑ` `ɒ` |
| **Misaki reduced vowels** | 2 | `ᵊ` (muted schwa), `ᵻ` (centralized `ɪ~ə`) |
| **Misaki diphthongs** | 6 | `A` (/eɪ/), `I` (/aɪ/), `O` (US /oʊ/), `Q` (UK /əʊ/), `W` (/aʊ/), `Y` (/ɔɪ/) |
| **Plosives / stops** | 12 | `p` `b` `t` `d` `ʈ` `ɖ` `c` `ɟ` `k` `ɡ` `q` `ʔ` |
| **Nasals** | 6 | `m` `n` `ɳ` `ɲ` `ŋ` `ɴ` |
| **Trills / taps / flaps** | 4 | `r` `ɾ` `ɽ` `T` (Misaki US flap) |
| **Fricatives** | 19 | `ɸ` `β` `f` `v` `θ` `ð` `s` `z` `ʃ` `ʒ` `ʂ` `ɕ` `ç` `ʝ` `x` `ɣ` `χ` `ʁ` `h` |
| **Approximants & laterals** | 9 | `ʋ` `ɹ` `ɻ` `j` `ɰ` `w` `ɥ` `l` `ʎ` |
| **Affricates** | 7 | `ʦ` `ʣ` `ʧ` `ʤ` `ʨ` `ʥ` `ꭧ` (`U+AB67`, retroflex /ʈʂ/) |
| **Special consonant token** | 1 | `S` (ID 35 - empirically renders as `/s/`) |
| **Stress & length** | 3 | `ˈ` (primary), `ˌ` (secondary), `ː` (length) |
| **Diacritics / modifiers** | 4 | `\u0303` (nasal tilde), `ʰ` (aspiration), `ʲ` (palatalization), `ᵝ` (labial/compressed) |
| **Pitch / tone arrows** | 4 | `↓` `→` `↗` `↘` |
| **Punctuation & space** | 14 | `;` `:` `,` `.` `!` `?` ` - ` `…` `"` `(` `)` `"` `"` ` ` |

---

## 2. Audition Lab Setup & Methodology

- **Environment:** Pinned Python 3.12 (`uv` `.venv`), `kokoro==0.9.4`, `misaki==0.9.4`, `torch==2.15.0`, `transformers==5.25.1`, `soundfile==0.14.0`, `scipy==1.18.1` (`audio_lab/requirements.lock.txt`).
- **6-Voice Cross-Lingual Panel (D06):** `af_heart`, `am_michael` (US English), `ef_dora` (Spanish), `ff_siwis` (French), `if_sara` (Italian), `jf_alpha` (Japanese).
- **Render Suite (1,746 WAVs, 0 errors, seed `42`):**
  - 58 consonants × 3 carrier frames (`CV`: `Cˈɑ, Cˈi, Cˈu.`; `VCV`: `ɑCˈɑ, iCˈi, uCˈu.`; `VC`: `ˈɑC, ˈiC, ˈuC.`) × 6 voices = 1,044 WAVs.
  - 31 vowels × 3 carrier frames (`CV`: `pˈV, tˈV, kˈV.`; `VCV`: `mˈVn, lˈVn, sˈVn.`; `ISO`: `ˈVː, ˈVː, ˈVː.`) × 6 voices = 558 WAVs.
  - 24 prosody/length/modifier/pitch/punctuation probes × 6 voices = 144 WAVs.
- **Phoneme Recognizer ("Ear"):** `facebook/wav2vec2-lv-60-espeak-cv-ft` (16 kHz resampled, 392-token espeak-IPA vocabulary). Evaluated both strict exact-symbol recall and grouped articulatory-family cross-voice mutual intelligibility.

---

## 3. Empirical Results: What Survives & What Collapses

### A. Consonants (58 tested)
- **Universal Tier 1 Core (13 sounds, 69%-96% strict across all 6 voices):**
  `v` (96%), `n` (96%), `b` (94%), `m` (94%), `z` (91%), `k` (91%), `d` (87%), `ɡ` (87%), `f` (87%), `l` (85%), `s` (74%), `t` (69%), `j` (69%).
- **Strong Context-Specific & Grouped-Family Winners:**
  - `p`: **94.4% in VCV**, 55.6% in CV; only drops in word-final VC (22.2%) where Kokoro voices it toward `b`.
  - `w`: **83.3% in CV**, 66.7% in VCV; drops in VC (16.7%, natural for a glide).
  - `ŋ`: **66.7% in VC (coda)** vs 5.6% in CV (onset) - strongly prefers syllable-final position.
  - `ʃ` (hushed sibilant family `{ʃ, ɕ, ʂ}`): **77.8% grouped (89% VCV, 5/6 voices ≥50%)**, beating `ʂ` (68.5%) and `ɕ` (59.3%).
  - `ʧ` (voiceless affricate family): **68.5% grouped (94% CV, 89% VCV, 6/6 voices ≥56%)**. Voiced `ʤ` drops to 0% in Japanese (`jf_alpha`).
  - `r` (rhotic family `{r, ɹ, ɾ}`): **64.8% grouped (72% VCV, 4/6 voices ≥50%)**, beating `ɹ` (61.1%) and `ɾ` (55.6%).
  - `h` vs `x` (back/glottal fricatives): both **46.3% grouped**; `h` beats `x` in VCV (**61% vs 50%**). `ʁ` hits 51.9% grouped (72% CV) but risks colliding with `r`; `χ` fails completely (5.6%).
- **Systematic Collapses (Dropped):**
  - Bilabial/velar fricatives collapse into stops/labiodentals: `β→v/b`, `ɸ→f`, `ɣ→ɡ`, `ʋ→v`.
  - Retroflex & palatal stops/nasals collapse into alveolars: `ʈ→t`, `ɖ→d`, `ɳ/ɴ/ɲ→n`, `c→ʨ`, `ɟ→ʤ`, `ʎ→ʤ/l`.
  - Dental fricatives collapse: `θ→s`, `ð→d` (0% in French).
  - Glottal stop `ʔ` collapses into `t`; Misaki `T` flap collapses into `d/t`; special token `S` renders as `s`.

### B. Vowels (31 tested)
- **Classic 5-Vowel Triangle Wins Cleanly (grouped cross-voice):**
  - `/a/`: **87.0%** (6/6 voices ≥67%; edges out `ɑ` at 83.3%).
  - `/i/`: **70.4%** (89% VCV; beats `ɪ` at 50%).
  - `/e/` (or `ɛ`): **53.7%-59.3%** (both **72% VCV**).
  - `/u/`: **53.7%** (4/6 voices ≥50%; beats `ɯ` 41% and `ʊ` 32%).
  - `/o/`: **51.9%** (61% VCV; beats `ɔ` 30%).
- **Diphthongs:** `I` (/aɪ/, 79.6%) and `W` (/aʊ/, 70.4%) render cleanly, but are not needed as separate phonemes if vowel sequences (`ai`, `au`) are allowed in phonotactics.
- **Systematic Collapses (Dropped):** Front rounded vowels (`y, ø, œ`) and central/reduced vowels (`ə, ᵊ, ᵻ, ɨ, ɯ, ɤ, ɜ, ɚ, ɐ, ʌ, ɒ, æ`) collapse into the 5 cardinal vowels across the 6-voice panel.

### C. Prosody, Length, Pitch & Punctuation Probes (144 WAVs)
- **Pitch / tone arrows (`↓`, `→`, `↗`, `↘`):** **NOT controllable across non-tonal voices.** All four produced nearly identical mean F0 (210-212 Hz) and negative declarative F0 slopes (`-91.7` to `-112.2 Hz/s`). **Conclusion: No lexical tone system.**
- **Vowel length (`ː`):** **Too weak for phonemic contrast.** `pˈɑːtɑ` (1.954s) vs `pˈɑtɑ` (1.946s) = +8 ms; `pˈiːti` (1.925s) vs `pˈiti` (1.838s) = +29 ms/vowel. **Conclusion: No phonemic vowel length via `ː`.**
- **Stress (`ˈ`, `ˌ`):** Works reliably when placed **immediately before the vowel**.
- **Punctuation pacing:** Works reliably. Compared to space-only (`2.038s`), commas (`2.258s`), semicolons (`2.308s`), em-dashes (`2.254s`), ellipses (`2.225s`), `?` (`2.250s`), and `!` (`2.225s`) add **~0.20-0.27s** of phrasing pause and intonation variation (`?` raises F0 std to 39.4 Hz).
- **Modifiers (`ʰ`, `ʲ`, `\u0303`, `ᵝ`):** Audible in some voices (and add 0.08-0.30s duration), but not uniformly recoverable across all 6 voices; avoid making them phonemic contrasts.

---

## 4. Locked Phoneme Inventory (25 Phonemes: 20 Consonants + 5 Vowels)

| Class | Phonemes | Count | Notes / Distribution |
|---|---|---:|---|
| **Stops (percussive beats)** | `p` `b` `t` `d` `k` `ɡ` | 6 | Symmetric 3-place × voicing. Avoid word-final `p` if coda voicing drift matters. |
| **Affricate (crisp punch)** | `ʧ` | 1 | 94% CV, 89% VCV, 6/6 voices ≥56%. |
| **Nasals (resonant hum)** | `m` `n` `ŋ` | 3 | Symmetric 3-place matching stops; **`ŋ` restricted to syllable coda** (67% VC vs 6% CV). |
| **Fricatives (airy/sustained)** | `f` `v` `s` `z` `ʃ` `h` | 6 | 2 voiced/voiceless pairs + hushed `ʃ` + airy `h` (61% VCV). |
| **Liquids & glides (melodic)** | `l` `r` `j` `w` | 4 | High sonority glue; `j, w` strongest in onset/intervocalic. |
| **Vowels (singing triangle)** | `a` `e` `i` `o` `u` | 5 | Maximally spaced 5-vowel system; diphthongs built from vowel pairs (`ai`, `au`, etc.). |

*Note on musicality:* Wide sonic contrast across 6 distinct articulatory textures with zero near-duplicates. Musicality and rhythm will be built structurally via **Phonotactics, Prosody (stress + punctuation phrasing), and Grammar**.

---

## 5. Decision Log Summary (D01-D10)

| ID | Decision | Rationale | Rejected Alternatives |
|---|---|---|---|
| **D01** | Text is primary channel; Kokoro-82M is rendering layer for human listeners | Agents are text LLMs; audio lets humans overhear | Audio-to-audio agent loop |
| **D02** | Pragmatic optimization framing (no human culture/personas) | Agents are language models; personalities emerge from LoRA | Fictional world-building / persona scripts |
| **D03** | Naturalistic typological standards in dependency order | Prevents ad-hoc relexification | Inventing words/grammar piecemeal |
| **D04** | Rhythmic/musical flow built into the language itself | Kokoro defaults to narrator prosody | Relying on TTS intonation alone |
| **D05** | Kokoro-82M direct phoneme mode; empirical inventory selection | Prevents choosing sounds TTS mangles | Designing phonology on paper first |
| **D06** | 6-voice cross-lingual panel (`af_heart`, `am_michael`, `ef_dora`, `ff_siwis`, `if_sara`, `jf_alpha`) | Tests universal intelligibility across distinct agent voices | English-only panel; 3-voice panel |
| **D07** | Machine-filtered, human-curated shortlisting | Eliminates broken sounds before human review | Pure numeric cutoff; ear-first |
| **D08** | Cross-voice mutual intelligibility + maximal contrast palette (refines D07) | Mirrors multilingual agents converging on mutually intelligible, non-overlapping textures; verified float32 `kokoro-v1_0.pth` | Designer manually picking from 89 isolated phonemes |
| **D09** | Lock **20 consonants** (`p, b, t, d, k, ɡ, ʧ, m, n, ŋ [coda], f, v, s, z, ʃ, h, l, r, j, w`) + **5 vowels** (`a, e, i, o, u`) | Matches WALS average (~21 C, ~6 V), 3-place stop+nasal symmetry, highest cross-voice intelligibility, wide sonic range | Keeping `x`/`ʁ`, dropping `ŋ`, separate diphthong tokens, Tier-3 exotic contrasts |
| **D10** | No lexical tone (`↓→↗↘`) or phonemic length (`ː`); use pre-vowel stress (`ˈ`, `ˌ`) + punctuation pacing | Empirically verified: arrows have flat/identical F0 slopes; `ː` adds negligible duration; `ˈ` before consonant hallucinates vowels | Tonal or mora-length phonology via Kokoro symbols |

---
