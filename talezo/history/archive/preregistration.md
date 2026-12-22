# Pre-Registration: Phonotactics, Vowel Sequences & Rhythm Evals (E0-E9)

**Status:** LOCKED - Approved by designer with 7 amendments (2026-12-06).  
**Locked inputs:** 25-phoneme inventory (D09: 20 consonants `p, b, t, d, k, ɡ, ʧ, m, n, ŋ [coda], f, v, s, z, ʃ, h, l, r, j, w` + 5 vowels `a, e, i, o, u`), no lexical tone / no phonemic vowel length, pre-vowel stress `ˈ` (D10), fixed predictable stress (D11).  
**Run Order (strict):** `E0 → E1 → E3 → E4 → E2 → E5/E6/E7/E8` (plus `E9` in parallel).  
**Rule:** Thresholds and selection rules below will **not** be altered after viewing E2 results. The E2/E7 accuracy floor is calibrated relative to the E0 ceiling and locked *before* E2 runs. Any forced deviation will be logged transparently in `DECISIONS.md`.

---

## 1. Verified Runtime & Tooling Stack

- **Hardware:** Apple Silicon (14-core, 24 GB unified memory, 41 GB free disk).
- **Senders (6 Kokoro-82M voices, float32 `kokoro-v1_0.pth`, seed `42`):**
  `af_heart`, `am_michael` (US English), `ef_dora` (Spanish), `ff_siwis` (French), `if_sara` (Italian), `jf_alpha` (Japanese).
  Direct phoneme input via `KPipeline.infer(model, phonemes, voice_pack, speed=...)`. Verified that `output.pred_dur` exposes exact per-token predicted frame durations and `speed` scales speaking rate cleanly.
- **Receivers (Whisper via `mlx-whisper` on Apple Silicon GPU + wav2vec2 control):**
  - 6 forced Whisper languages: `en`, `es`, `fr`, `it`, `ja`, `zh`.
  - 3 Whisper sizes representing weak → strong ears:
    1. `mlx-community/whisper-tiny` (weak ear, ~39M)
    2. `mlx-community/whisper-small-mlx` (mid ear, ~244M)
    3. `mlx-community/whisper-large-v3-turbo` (strong ear, ~809M)
  - Control receiver (language-neutral): `facebook/wav2vec2-lv-60-espeak-cv-ft`.
  - Priming comparison: **unprimed** (empty `initial_prompt`) vs. **primed** (candidate lexicon / carrier vocabulary passed as `initial_prompt`).
- **Transcript-to-Phoneme G2P (verified):**
  - `phonemizer-fork` + `espeakng-loader` with verified language codes: `en-us`, `es`, `fr-fr`, `it`, `ja`, `cmn`.
  - Japanese pre-step: `pykakasi` converts any Whisper kanji output to hiragana/katakana before `espeak-ng` (`ja`), since `espeak-ng` alone reads kanji as English `"chinese letter"`.
  - Documented deterministic mapping table (`g2p_to_25.json`) projects receiver IPA into the 25-phoneme inventory, validated on known ground-truth words before scoring.
- **Channel Conditions (deterministic on-the-fly degradation, seeded per clip + condition):**
  1. `clean`: raw 24 kHz → 16 kHz resampled Kokoro audio.
  2. `room_20db`: synthetic room impulse response ($RT_{60} \approx 0.35\text{ s}$, exponential-decay diffuse tail + early reflections) + 300-3400 Hz 4th-order Butterworth bandpass (cheap speaker/mic) + pink/babble-shaped additive noise at **20 dB SNR**.
  3. `room_10db`: same room IR + 300-3400 Hz bandpass + additive noise at **10 dB SNR** (**primary tournament channel**).
  4. `room_5db`: same room IR + 300-3400 Hz bandpass + additive noise at **5 dB SNR** (stress test).

---

## 2. Carrier Design, Decoding Algorithm & Scoring Function

- **Carriers:** Never evaluate isolated syllables. Target units/words are embedded in **5-item comma-separated nonce lists** (e.g. `pˈata, mˈano, sˈila, kˈoru, tˈemi.`) with balanced positions (1st-5th) and randomized neighbors; frame ID, position, and neighboring phonemes are logged for every item.
- **Limitation (explicit):** *Comma-separated nonce lists are not connected speech.* Coarticulation across unstressed function words, phrase-level prosodic reduction, and syntactic rhythm in continuous sentences will differ and must be validated later once morphology and syntax exist.
- **Decoding Algorithm (Lexicon-Constrained Segmentation of the Phoneme Stream):**
  - Convert the receiver's ASR transcript to a continuous phoneme string $y = y_1 \dots y_M$ in the 25-phoneme space (stripping punctuation/spaces, since ASR word boundaries may be wrong).
  - Run **dynamic programming (Viterbi) lexicon-constrained segmentation** over $y$ to find the sequence of lexicon words $w_1, \dots, w_K$ (from the $N$-word lexicon) minimizing total E1 confusion-weighted Levenshtein cost $\sum_{k=1}^K d_r(w_k, y[i_{k-1}:i_k]) + \lambda K$ (where $d_r$ uses the receiver-specific substitution/insertion/deletion costs learned in E1 and $\lambda$ is a small word-insertion penalty tuned on dev).
  - Evaluate word identification accuracy by aligning the decoded word sequence $\hat{w}_1 \dots \hat{w}_K$ against the intended 5-word sequence.
- **Alignment & Unit Metrics:**
  - Levenshtein alignment in the 25-phoneme space separating **substitutions (S)**, **deletions (D)**, and **insertions / epenthesis (I)**, plus **PER = (S + D + I) / N**.
  - Feature-level confusion breakdown (voicing, place, manner).
  - **Worst-channel & marginal metrics:** On the 12-grammar dev sweep, judge **worst sender** ($\min_s \overline{\text{Acc}}_s$) and **worst receiver** ($\min_r \overline{\text{Acc}}_r$) as marginals (each backed by ≥ 360 words/grammar), alongside pairwise cell estimates. On finalists (held-out confirmation), evaluate **≥ 200 words per sender-receiver pair** so pairwise worst-channel $\min_{s,r} \text{Acc}(s, r)$ is tightly powered.
  - **Statistics:** 1,000-resample bootstrap 95% CIs; mixed-effects / factorial regression (onset × nucleus × coda + sender + receiver random effects); strict **dev vs. held-out** split (select on dev, confirm on held-out).

---

## 3. Pre-Registered Evals, Thresholds & Selection Rules (Strict Order)

### E0 - Real-Word Pipeline Ceiling Calibration (Runs First)
- **Items:** 50 common real content words per receiver language (`en, es, fr, it, ja, zh`, packed into 10 lists of 5 words) rendered with Kokoro's native voice for each language (`af_heart`, `ef_dora`, `ff_siwis`, `if_sara`, `jf_alpha`; for `zh`, `zf_xiaobei` verified from Kokoro-82M) and decoded by Whisper forced to that same language (`tiny`, `small`, `large-v3-turbo`) at `clean` and `room_10db`, through the exact G2P + 25-phoneme mapping + lexicon-constrained segmentation pipeline.
- **Output:** Per-language ceiling accuracy $C_r$ and worst-language ceiling $C_{\min} = \min_r C_r$ at `room_10db` (`large-v3-turbo`).
- **Floor calibration (locked before E2):** Set the E2/E7 accuracy floor to **`min(90%, 0.95 × C_min)`** (i.e., 90% if the real-word ceiling is ≥ 94.7%, or 95% of the empirical real-word ceiling if pipeline/G2P noise caps real words lower), and log the exact locked number in `DECISIONS.md` before E2 begins.

### E1 - Full Channel Matrix (Units)
- **Items (530 units, packed 5/carrier = 106 carriers × 6 senders = 636 clean renders):**
  - 5 `V`, 100 `CV` (20 onsets × 5 vowels; `ŋ` in onset is negative control), 300 `CVN` (20 × 5 × `{m, n, ŋ}`), 15 `VN`, 25 ordered `VV` pairs, 25 glide-contrast pairs (`jV`/`wV` vs `iV`/`uV`), and 60 extended coda probes (`l, r, s`, word-final stops `p, t, k, b, d, ɡ`).
- **Decoded on:** All 6 senders × 6 Whisper languages × 3 sizes + wav2vec2, on `clean` and `room_10db` (plus `room_20db` and `room_5db` on a stratified 20% subset for the SNR curve).
- **Outputs:** Per-unit PER (S/D/I), per-receiver epenthesis rate, and the **learned confusion-cost matrix** $C_r(x \to y)$ used in E2 and E4.

### E3 - Vowel-Sequence Admission (Runs on E1 `VV` + glide-contrast items)
- **Admission rule (all 3 required):**
  1. Recovered as a two-vowel sequence (not merged into 1 vowel) by **≥ 4 of 6 receiver languages** AND **≥ 4 of 6 senders** at `room_10db` (`large-v3-turbo` and `small` mean).
  2. **Collision rate < 15%** with glide-containing alternatives (e.g. `ia` vs `ja`, `ua` vs `wa`).
  3. Identical pairs (`aa, ee, ii, oo, uu`) explicitly tested and expected to fail (confirming D10).
- Also compares hiatus (`a.i` with stress cue) vs. tautosyllabic diphthong rendering (`ai`).

### E4 - Junctions & Boundaries
- **Items:** Nasal coda `{m, n, ŋ}` × all 19 onset consonants + 5 vowels (assimilation & `ŋV` check); word-final `V#V` hiatus vs. `N#V` resyllabification; identical sounds across boundary (`t#t`, `s#s`, `n#n`, `a#a`).
- **Ban/discourage rule:** Any junction with **> 25% error/epenthesis** in the worst receiver language at `room_10db` is flagged **illegal** and excluded from the E2 lexicon generator.

### E2 - 12-Grammar Phonotactic Tournament (Main Decision)
- **Factorial grid (2 × 2 × 3 = 12 grammars):**
  - **Onset (2):** `C` vs. `C` + liquid cluster (`{p,b,t,d,k,ɡ,f} + {l,r}`).
  - **Nucleus (2):** `V` vs. `V` + E3-admitted vowel sequences.
  - **Coda (3):** `none` vs. `assimilated nasal` (`m` before `p/b`, `ŋ` before `k/ɡ` or word-final, `n` elsewhere) vs. `nasal + {l, r, s}`.
- **Decision lexicon size:** **Decide on N = 500 words** (generated via max-min sampling under the E1 confusion-weighted edit distance, respecting E4 illegal junctions, at the shortest syllable count meeting minimum separation). **N = 2,000** is run on the top finalists as a **sensitivity check**.
- **Evaluation split:**
  - **Dev sweep (all 12 grammars):** 60 dev words/grammar (12 carriers × 5 words) × 6 senders = 360 words per receiver marginal and 360 words per sender marginal, decoded via lexicon-constrained segmentation across all 6 receiver languages (primed & unprimed, `large-v3-turbo` + `small` + wav2vec2 control) at `clean` and `room_10db` (plus `room_20db` and `room_5db` SNR curve).
  - **Held-out finalist confirmation (top 2-3 grammars):** **200 held-out words per sender-receiver pair** (40 carriers × 5 words × 6 senders) decoded across all 6 receiver languages × all 3 Whisper sizes (`tiny`, `small`, `large-v3-turbo`) + wav2vec2 control, primed & unprimed, at `room_10db` (plus N = 2,000 sensitivity).
- **Primary metric - Information Rate (bits/sec):**
  $$\text{IR} = \frac{\log_2 N}{\text{mean word duration (s)}} \times \text{word identification accuracy}$$
- **Pre-registered selection rule:**
  1. Filter to grammars whose worst-marginal (dev) and worst-pair (held-out finalist) accuracy at `room_10db` (primed, `large-v3-turbo`) meets the **E0-calibrated floor** (`min(90%, 0.95 × C_min)`).
  2. Among passing grammars, pick the **highest Information Rate (bits/sec)** at N = 500, confirmed on held-out.
  3. **E5 Rhythm tie-breaker:** If two passing grammars are within **5% relative Information Rate**, pick the one with higher **beat-strength / syllable regularity** while staying within natural-language `%V`, `ΔC`, and `nPVI` reference bounds (Ramus et al. 1999; Grabe & Low 2002).

### E5 - Rhythm & Musicality (Computed from Kokoro `pred_dur` + Audio Envelope)
- Metrics per grammar: `%V`, `ΔC`, `nPVI-V`, `nPVI-C` (from Kokoro `pred_dur`), syllable-interval CV, **4-5 Hz amplitude-envelope modulation peak sharpness** (beat-strength proxy), and light/heavy syllable alternation rate.

### E6 - Fixed Predictable Stress Placement & Render Verification (D11)
- Because receivers only see ASR text, stress is **fixed and predictable** (D11).
- Test three fixed rules on the E2 winning grammar: **initial**, **penultimate**, and **final** `ˈ` across all 6 senders × speeds (`0.8, 1.0, 1.2, 1.4`).
- Select placement by E2 decoding accuracy + E5 rhythmic regularity, and confirm via an acoustic classifier (duration, intensity, F0) that Kokoro renders the chosen fixed stress reliably across all 6 senders.

### E7 - Speaking-Rate Sweep
- Test Kokoro `speed ∈ {0.8, 1.0, 1.2, 1.4}` on E2 winner and runner-up across all 6 senders × 6 receivers at `room_10db`.
- **Rule:** Pick the fastest speed keeping worst-channel accuracy at or above the E0-calibrated floor; report bits/sec.

### E8 - Punctuation Pacing as Phrasing Tool
- Test phrase lengths of **2, 3, 4, 6, and 8 words** delimited by `,`, `;`, ` - `, or space-only at `room_10db` and `room_5db`.
- **Rule:** Select the phrase length and delimiter maximizing word accuracy per second in noise.

### E9 - Tokenizer Probe (Parallel, No Audio)
- **Target tokenizers (verified on Hugging Face):**
  1. **`Qwen/Qwen3-8B`** (151,936 vocab - shared identically by PrismML 1-bit Bonsai and Ternary Bonsai).
  2. **`google/gemma-4-E4B-it`** (262K vocab - newest Gemma on Hugging Face; if gated without HF token, use an identical-tokenizer ungated mirror such as `unsloth/gemma-4-E4B-it` or `unsloth/gemma-3-4b-it`, logged transparently).
- Test 3 candidate spellings on the E2 winning lexicon: (1) bare phonemic letters, (2) hyphenated syllables (`pa-ta-ka`), (3) space-separated words with punctuation phrasing.
- Measure **tokens/syllable**, **tokens/word**, and **% single-syllable = single-token**.
