# Design Decisions Log

A running log of all design decisions for the LLM-agent conlang, with rationale and rejected alternatives.

---

## Baseline Decisions (from `HANDOFF.md`)

### D01 - Primary Channel & Speech Layer
- **Decision:** Text (phonemic spelling) is the primary agent-to-agent channel; neural TTS (`Kokoro-82M`) is a rendering layer for human listeners in an installation.
- **Reason:** Agents operate natively on text; audio exists so humans can overhear a natural-sounding conversation they are not part of.
- **Rejected alternative:** End-to-end audio-to-audio agent loop (unnecessary complexity; agents are text LLMs).

### D02 - Framing: Pragmatic Optimization History (No Human World-Building)
- **Decision:** Motivate language structure through four pragmatic pressures on unsupervised LLM agents: (1) renderability via Kokoro, (2) recoverability via a phoneme recognizer, (3) agent conditions (text channel, finite context, divergent memories, no shared senses), and (4) heritage/learnability + token efficiency. No fictional human culture or persona scripts.
- **Reason:** Agents are language models, not fictional humans; personalities should emerge from LoRA training.
- **Rejected alternative:** Fictional world-building / persona-scripted roleplay (e.g., SillyTavern or persona-heavy TinyTroupe).

### D03 - Naturalistic Design Standard & Order
- **Decision:** Follow natural-language typological tendencies (deviations must be deliberate and logged) and design in dependency order: Purpose → Phonology → Phonotactics → Prosody → Morphology → Syntax → Categories → Lexicon → Orthography → Grammar/Corpus → LoRA Training.
- **Reason:** Prevents piecemeal ad-hoc relexification.
- **Rejected alternative:** Inventing vocabulary or grammar before locking down the sound system.

### D04 - Aesthetic Target
- **Decision:** Build rhythmic, pseudo-musical flow directly into the language's phonology, syllable structure, and grammar rather than relying on TTS prosody alone.
- **Reason:** Kokoro defaults to narrator-style prosody; musicality must come from the language itself.
- **Rejected alternative:** Leaving rhythm purely to TTS intonation or post-processing.

### D05 - TTS Engine & Empirical Phoneme Selection
- **Decision:** Use `hexgrad/Kokoro-82M` with direct phoneme input (`KPipeline.generate_from_tokens`), treating its verified `config.json` vocabulary (114 active tokens, 510-token max pass) as the language's "vocal tract" and selecting the final phoneme inventory empirically via an Audition Lab.
- **Reason:** Kokoro only reliably renders phonemes in its training vocabulary; empirical testing prevents choosing sounds that distort or collapse.
- **Rejected alternative:** Designing a phoneme inventory on paper first and hoping the TTS renders it cleanly.

---

## Section 2: Phonology & Audition Lab (In Progress)

### D06 - Audition Lab Voice Panel
- **Decision:** Audition across a **6-voice cross-lingual panel**: `af_heart`, `am_michael` (US English), `ef_dora` (Spanish), `ff_siwis` (French), `jf_alpha` (Japanese), and `if_sara` (Italian).
- **Reason:** Identifies phonemes that render cleanly and stably across diverse voices (fitting a multi-agent installation with distinct voices) while exposing language-specific strengths and weaknesses.
- **Rejected alternatives:** English-only panel (too narrow for cross-lingual sounds); smaller 3-voice panel (less coverage of voice diversity).

### D07 - Shortlisting & Ranking Method
- **Decision:** **Machine-filtered, human-curated.** Run all ~89 consonants and vowels through Kokoro and the wav2vec2 phoneme recognizer first, sort into Tiers 1-3 (rock-solid, conditional, drop), then present passing and borderline sounds on an interactive listening sheet for human aesthetic rating and balanced inventory selection.
- **Reason:** Filters out broken or heavily confusable sounds automatically while keeping human aesthetic judgment and natural typological symmetry in control of the final inventory.
- **Rejected alternatives:** Pure weighted numeric cutoff (risks lopsided sound grids); ear-first before recoverability testing (wastes listening time on sounds that fail recoverability).

### D08 - Cross-Voice Mutual Intelligibility & Maximal Contrast Principle (Refines D07)
- **Decision:** Select the phoneme inventory primarily by **cross-voice mutual intelligibility** across the 6-language voice panel (sounds that agents with different "accents" can all pronounce and transcribe reliably) combined with **maximal acoustic contrast** (one clear winner per articulatory family, no near-duplicates, wide range of textures: percussive stops, sustained fricatives, guttural, nasals, liquids/glides, and cardinal vowels). Build musicality through phonotactics, prosody, and grammar rather than manual ear-picking of isolated phonemes.
- **Model check:** Verified full-precision float32 `kokoro-v1_0.pth` (327 MB) is used, not a quantized model.
- **Reason:** Directly mirrors the pragmatic optimization framing (multilingual agents converging on mutually intelligible, non-confusable sounds) while giving downstream grammar a wide sonic palette for rhythm and musicality.
- **Rejected alternative:** Designer manually rating 89 isolated phonemes out of context.

### D09 - Locked Phoneme Inventory (20 Consonants + 5 Vowels = 25 Phonemes)
- **Decision:**
  - **Consonants (20):**
    - Stops (6): `p, b, t, d, k, ɡ` (symmetric 3-place × voiced/voiceless)
    - Affricate (1): `ʧ` (69% grouped, 94% CV, 6/6 voices ≥56%)
    - Nasals (3): `m, n, ŋ` (`ŋ` restricted to syllable-final coda, where it hits 67% vs 6% onset - matches stops `p/b, t/d, k/ɡ` in place symmetry)
    - Fricatives (6): `f, v, s, z, ʃ, h` (`ʃ` wins hushed sibilants at 78% / 89% VCV; `h` chosen over `x` for higher VCV clarity 61% vs 50% and broader cross-lingual naturalness)
    - Liquids & glides (4): `l, r, j, w` (`r` wins rhotics at 65% / 72% VCV)
  - **Vowels (5):** `a, e, i, o, u` (classic maximally-spaced 5-vowel triangle; diphthongs handled phonotactically as vowel sequences like `ai`, `au` rather than separate tokens).
  - **Allophonic / Kokoro rendering note:** In Kokoro-82M phoneme strings, use IPA `ɡ` (`U+0261`, not ASCII `g`), and note that `ɛ` renders slightly stronger than `e` in some English voices (59% vs 54% grouped; both 72% VCV) - exact Kokoro rendering symbol for `/e/` can be tuned during phonotactics/orthography.
- **Reason:** Sits right on the WALS natural-language average (~21 C, ~6 V), maximizes cross-voice mutual intelligibility across all 6 languages, eliminates near-duplicate collapses, and provides wide sonic contrast (percussive stops, punchy affricate, airy/hushed fricatives, resonant nasals including coda `ŋ`, flowing liquids/glides, and singing cardinal vowels).
- **Rejected alternatives:** Keeping guttural `x` or uvular `ʁ` (harsher or collides with `r`); dropping `ŋ` (loses 3-place nasal symmetry and resonant coda texture); adding separate diphthong phonemes `I`/`W` (cleaner to derive from vowel sequences); keeping Tier-3 contrasts (`θ, ð, β, ɸ, ɣ, ʈ, ɖ, ɲ, ɳ, ɴ, ʔ, y, ø, œ, ə, ɯ, ɤ`, etc.) which collapsed across voices.

### D10 - Prosody & Rendering Constraints Verified in Kokoro-82M
- **Decision:**
  - **No lexical tone / pitch-accent system** via Kokoro pitch arrows (`↓, →, ↗, ↘`).
  - **No phonemic vowel length** via `ː`.
  - **Use stress (`ˈ`, `ˌ`) and punctuation (`, ; - … ? !`)** as the primary TTS prosodic tools, with stress marks always placed **immediately before the vowel** (`pˈa`, never `ˈpa`).
- **Reason:** Empirical probes across all 6 voices showed: (1) all four pitch arrows yielded identical declarative F0 slopes (`-92` to `-112 Hz/s`), (2) `ː` added negligible duration (+8 ms on `ɑ`, +29 ms/vowel on `i`), (3) placing `ˈ` before a consonant causes Kokoro to hallucinate spurious leading vowels, and (4) punctuation reliably adds ~0.20-0.27s of natural phrasing pause.
- **Rejected alternatives:** Designing a tonal or mora-length language relying on Kokoro arrows or `ː`.

---

## Section 3 & 4: Phonotactics, Vowel Sequences & Rhythm (In Progress)

### D11 - Fixed Predictable Stress (No Lexical Stress)
- **Decision:** Stress is **fixed and predictable** (not phonemic/lexical). E6 will select the best fixed placement (initial, penultimate, or final) based on E2 decoding accuracy and E5 rhythm, and confirm acoustic renderability across all 6 senders.
- **Reason:** In the physical-room scenario, receivers only see ASR text transcripts, which do not mark stress; therefore stress cannot carry lexical information. Fixed stress still provides consistent rhythmic beat and word-boundary cues.
- **Rejected alternative:** Contrastive lexical stress (unrecoverable from ASR text transcripts).

### D12 - E0-Calibrated Accuracy Floors (SUPERSEDED by Paired CI-Based Comparisons)
- **Status:** **SUPERSEDED** by paired bootstrap 95% CI comparisons between candidate grammars under identical conditions (kept here for historical audit trail).
- **Historical Floor Values (logged):**
  - Original pre-tournament floor: **`55.1%`** (`0.95 × 58.0% zh`) at `room_10db` (`large-v3-turbo`, primed), from E0 ceilings (`it 100%`, `es 98%`, `en 96%`, `fr 82%`, `ja 72%`, `zh 58%`).
  - Revised diagnostic reference floors: **`68.4%`** (`0.95 × 72.0% ja`, 5-language `en/es/fr/it/ja` with Katakana priming; `zh` reported separately) and **`77.9%`** (`0.95 × 82.0% fr`, 4-language Latin core).
- **Reason for superseding:** Absolute single-number floors are fragile to priming-window size, receiver script conventions (`espeak-ng -v ja` Latin letter-naming bug vs Katakana priming), and tonal-language E0 homophony (`zh`). Paired bootstrap 95% CIs on accuracy and error-penalized information rate under strictly identical conditions provide a cleaner, assumption-free decision criterion.

### D13 - Phonotactic Grammar LOCKED: `C_V_none` (CV Syllables, 3-Syllable Words, 19C + 5V, `ŋ` Dropped)
- **Status:** **LOCKED** (designer-approved 2026-12-06)
- **Rule:**
  - **Active Phoneme Inventory (`24` phonemes):** **19 consonants** (`p, b, t, d, k, ɡ, ʧ, m, n, f, v, s, z, ʃ, h, l, r, j, w`) + **5 vowels** (`a, e, i, o, u`). **`ŋ` is dropped** from D09 because `ŋ` was coda-only and `C_V_none` has no codas.
  - **Syllable Template:** Strictly open **`CV`** (no onset clusters, no diphthongs/VV, no codas). **Homorganic glide+vowel syllables `ji` (`yi`) and `wu` are banned** (leaving **93 legal CV syllables**): in E1 (`results/e1/e1_results.csv`), both scored far below the CV median across all conditions:
    - `room_10db` (`large-v3-turbo`, 95 CVs, median `20.8%`; 4-Latin median `22.6%`): **`ji` = `5.6%`** (rank `93/95`, 4-Latin `6.9%`), **`wu` = `8.3%`** (rank `85/95`, 4-Latin `11.7%`).
    - `clean` (`large-v3-turbo`, 91 CVs, median `44.4%`): **`ji` = `18.1%`** (`85/91`), **`wu` = `28.9%`** (`72/91`); `clean` `wav2vec2` control (median `83.3%`): **`ji` = `50.0%`**, **`wu` = `50.0%`** (`86/91`).
  - **Word Length (`N = 500` lexicon):** **3 syllables (`CV-CV-CV`)**, no `ji`/`wu`, no identical adjacent syllables or adjacent identical consonants, generated by max-min sampling under E1 confusion-weighted distance (lexicon_500.csv, lexicon_500.json; `500/500` unique D17 spellings, min E1 NN dist `1.554`, median `2.794`).
- **Evidence (`results/revision/finalists_consistent_summary.csv`, `finalists_pairwise_bootstrap.csv`, `disjoint_priming_summary.csv`):**
  - **Consistent held-out comparison (200 words/pair, `room_10db`, `large-v3-turbo`):** `C_V_none` decisively beat both `CL_V_nasal_assim` (with `dl/tl` banned) and `C_V_nasal_assim` with paired bootstrap 95% CIs strictly excluding zero (`p < 0.001`):
    - Active-lexicon 50-word priming (`fixed50_primed_kata`, target words included in prompt): **`73.1%` all-6 acc** (`76.3%` 4-Latin, `worst_rx = fr 62.6%`, `9.735 bps` raw IR, **`8.490 bps` penalized IR**), beating `CL_V_nasal_assim` by `+6.38% [+4.33%, +8.32%]` and `+0.634 bps [+0.316, +0.938]` penalized IR.
    - Unprimed (`0`-word disjoint): **`25.0%` all-6 acc** (`2.124 bps` penalized IR), beating `CL_V_nasal_assim` by `+8.93% [+7.15%, +10.69%]` and `+0.876 bps [+0.688, +1.066]` penalized IR.
  - **Strictly disjoint style-word priming (`0 / 20 / 50 / 100` style words from `lex[0:100]`, tested on disjoint `lex[100:130]`):**
    - `0` words: `24.2%` all-6 (`2.052 bps` penalized IR)
    - `20` disjoint style words: **`43.2%`** (`4.315 bps`, `+18.98% [+14.81%, +23.33%]`)
    - `50` disjoint style words: **`45.7%`** (`4.638 bps`, `+21.48% [+17.41%, +25.56%]` - **plateau / sweet spot**)
    - `100` disjoint style words (224-token Whisper prompt cap): **`45.5%`** (`4.614 bps`, `+21.30% [+16.85%, +25.56%]`)
    - Separating gains: style-only priming (orthotactic/phonotactic conditioning) contributes **`+21.5%`**, and active-vocabulary priming contributes an additional **`+27.4%`**.
- **Rhythm note:** Pure `CV` is hyper-vocalic (`%V = 60.0%` vs Ramus et al. 1999 `40.1%-53.1%`, `ΔC = 13.98 ms`), with natural-range `nPVI-V = 40.36` (Grabe & Low 2002 `27-70`) and `mod_peak = 5.22 Hz` (Ding et al. 2017 `4.0-5.5 Hz`). Musicality and rhythmic contrast will be built at the phrase/grammar/prosody layer rather than via fragile consonant clusters.

### D14 - Vowel Sequences, `dl/tl` Ban & Cross-Syllable Junctions
- **Status:** PROPOSED (empirically selected per `PREREG.md` E3 + E4 + Revision 3)
- **Date:** 2026-12-06 (Revised)
- **Rule:**
  1. **No vowel sequences (`VV`) admitted** (`0 of 25` cleared E3; all 5 identical pairs `aa-uu` scored `2.8%-8.3%`; top-3 diphthongs `ai, ei, oi` hurt accuracy in E2).
  2. **Ban `tl` and `dl` onsets** in any `CL` grammar (cross-linguistically marked; absent in all 6 modeled languages).
  3. **Ban identical geminates and severe cross-syllable junctions** (`mean_err > 0.70` at `room_10db` unprimed; 86/99 E4 junctions banned).
  4. **Nasal-coda + cluster (`N#CL`) junctions (`results/revision/ncl_junctions.csv`):** All 16 tested `N#CL` junctions scored below `0.70` (`0.475-0.691` overall), with velar `ŋ+CL` (`ŋ+kl` 69.1%, `ŋ+ɡr` 67.0%) and `m+bl` (68.2%) / `n+fl` (68.5%) hardest, and `m+br` (47.5%) / `m+pr` (50.6%) / `n+tr` (50.6%) cleanest.
- **Logged PREREG Deviation:** `PREREG.md` Section 3 specified banning any junction exceeding `25%` worst-receiver error at 10 dB unprimed. Because **99 of 99** unprimed junctions exceeded `25%` worst-receiver error (below E0 ceiling), we relaxed the ban cutoff to `mean_err > 0.70` (banning 86/99 severe junctions + all geminates).

### D15 - Fixed Stress Placement LOCKED: `medial` (2nd-Syllable / Penultimate Stress)
- **Status:** **LOCKED** (designer-approved 2026-12-06)
- **Date:** 2026-12-06
- **Rule:** Place Kokoro's pre-vowel stress marker `ˈ` (D10) on the **2nd (`medial` / penultimate) syllable** of every 3-syllable content word (e.g., `danˈeme`, `fuhˈowu`). Stress is strictly fixed and non-contrastive (D11).
- **Evidence (`results/e6/e6_locked_3syll_wholeword.csv`, `e6_locked_3syll_withinpos.csv`, `e6_locked_3syll_asr.csv`):**
  - **Whole-word prominence (40 locked 3-syllable words × 6 senders, `N = 240`/placement; Stressed − Mean Unstressed):**
    - **`medial` (syll 2 / penultimate):** **ONLY placement positive on all 3 acoustic cues** - Duration `+2.45 ms [+0.6, +4.2]` (`d = +0.17`), Intensity `+1.57 dB [+0.72, +2.42]` (`d = +0.23`), F0 `+1.61 st [+1.17, +1.96]` (`d = +0.61`).
    - **`initial` (syll 1):** Strongest F0 (`+2.69 st [+2.38, +3.06]`, `d = +1.13`) and Intensity (`+2.25 dB [+1.34, +3.14]`, `d = +0.32`), neutral Duration (`+0.16 ms`, `d = +0.01`).
    - **`final` (syll 3):** Swamped by word-final declination - Duration `-25.05 ms` (`d = -1.71`), Intensity `-4.02 dB` (`d = -0.64`), F0 `+0.11 st` (`d = +0.04`).
  - **Within-position `ˈ` effect (same syllable stressed − unstressed):** `initial` F0 `+1.56 st` (`d = +0.65`), RMS `+0.61 dB` (`d = +0.28`); `medial` F0 `+1.15 st` (`d = +0.60`), RMS `+0.30 dB` (`d = +0.17`); `final` F0 `+1.31 st` (`d = +0.98`), RMS `-1.11 dB` (`d = -0.34`).
  - **ASR word accuracy on locked 3-syllable `C_V_none` (50 disjoint style words, `room_10db`):** **`medial` = `45.65%` all-6 (`48.19%` 4-Latin)** vs `final` `41.11%` (`45.56%`) vs `initial` `36.30%` (`37.22%`).
- **Rejected alternatives:** `initial` (lowest ASR accuracy `36.30%`), `final` (word-final declination erases acoustic prominence).

### D16 - Speaking Speed (`1.0x`) & Punctuation Phrasing (`4-8` Words, Semicolon `;`)
- **Status:** PROPOSED (empirically selected per `PREREG.md` E7 + E8)
- **Date:** 2026-12-06
- **Rule:**
  1. **Kokoro speaking speed = `1.0x`.** On `CL_V_nasal_assim` at `room_10db`: `0.8x` = `72.3%` (`8.14 bps`), **`1.0x` = `68.8%` (`9.73 bps`, peak)**, `1.2x` = `58.1%` (`9.52 bps`), `1.4x` = `30.7%` (`6.42 bps`).
  2. **Phrase cadence = `4-8` words delimited by semicolons (`;`).** At `room_10db`, `8`-word `;` delivers `1.322 acc w/s` (`71.6%` acc) and `4`-word `;` peaks in raw accuracy (`73.8%`). Crucially, in harsh noise (`room_5db`), bare spaces collapse (`43.4%`, `0.837 acc w/s`) while **`8`-word `;` ranks #1 overall (`1.045 acc w/s`, `56.1%` acc)**.
- **Evidence:** `results/e7/e7_speed_summary.csv`, `results/e8/e8_phrasing_summary.csv`.

### D17 - Baseline Phonemic Orthography: Bare Digraphs (`ch, sh, ng, g, y`)
- **Status:** PROPOSED (empirically selected per `PREREG.md` E9)
- **Date:** 2026-12-06
- **Rule:** Write words as **bare (unhyphenated) phonemic ASCII** using intuitive digraphs (`ch` for `ʧ`, `sh` for `ʃ`, `ng` for `ŋ`, `g` for `ɡ`, `y` for `j`). Do not insert syllable hyphens or replace digraphs with single-letter `c/x/q` codes.
- **Evidence (`results/e9/e9_tokenizer_probe.csv` on the 500-word `CL_V_nasal_assim` lexicon):**
  - `Qwen/Qwen3-8B` (identical tokenizer to PrismML 1-bit & Ternary Bonsai): **`digraph` bare = `2.636` tok/word (`1.318` tok/syll, `54.5%` 1-syll=1-tok)** vs `one_char_c_x_q` bare `2.770` tok/word (`50.4%`) and hyphenated `3.672` tok/word.
  - `google/gemma-4-E4B-it` (newest ungated Gemma on HF): **`digraph` bare = `2.360` tok/word (`1.180` tok/syll, `72.7%` 1-syll=1-tok)** vs `one_char_c_x_q` bare `2.506` tok/word (`61.6%`) and hyphenated `3.394` tok/word.


---

## Section 5: Morphology & Affixation (In Progress)

### D18 - Agglutinative Morphology with Fixed-Order Monosyllabic (CV) Affixes
- **Status:** **LOCKED** (designer-specified 2026-12-06)
- **Date:** 2026-12-06
- **Rule:**
  - The language is **agglutinative**: grammatical categories are expressed by concatenating invariant, single-syllable **`CV` affixes** onto 3-syllable `C_V_none` roots in a **fixed slot order** (no fusional portmanteaus or stem-internal changes).
  - Fixed stress remains on the **root's 2nd syllable** (D15: `CV-ˈCV-CV`, regardless of attached prefixes/suffixes).
  - Affix inventory is drawn from the **top-recovering CV syllables** in E1 (excluding banned `ji`/`wu`).
  - Affix position (**suffix-only** vs **prefix-only** vs **mixed 1-prefix + suffixes, Nahuatl-style**) is to be decided empirically via the Affix-Position Eval (E10).


### D19 - Affix Position LOCKED: `suffix_only` (`ROOT + [S1] + [S2] + [S3]`)
- **Status:** **LOCKED** (designer-approved 2026-12-06)
- **Date:** 2026-12-06
- **Rule:** Attach all fixed-order monosyllabic `CV` affixes as **suffixes** (`ROOT + [S1] + [S2] + [S3]`), keeping the 3-syllable root anchored at word onset with fixed stress on syllable 2 (`CV-ˈCV-CV...`).
- **Evidence (`results/e10/e10_affix_summary.csv`, `e10_affix_pairwise.csv`, `e10_affix_by_count.csv`):**
  - Tested 60 locked roots (`lexicon_500.csv` indices `100..159`) × 1-3 affixes drawn from the top-8 E1 CV syllables (`S1: ma, ko`; `S2: na, no, me`; `S3: do, ki, la`) across all 6 senders × 6 receivers at `room_10db` (`large-v3-turbo`, Katakana for `ja`), decoded via exact 500-root × 3-slot finite-state morphological Viterbi (`100%` noiseless sanity check).
  - **`context_primed` (active block of 20 roots + 8 affixes):**
    - **`suffix_only`:** **Root `69.3%` `[66.8%, 71.7%]`**, Affix active `48.2%` (bundle `35.7%`), **Exact-word `30.1%` `[27.6%, 32.6%]`**.
    - Beats `prefix_only` (`57.5%` root, `27.4%` exact) by **`+11.76% [+8.80%, +14.54%]`** on root and `+2.73% [-0.28%, +5.70%]` on exact word.
    - Beats `mixed` Nahuatl-style (`59.6%` root, `25.1%` exact) by **`+9.68% [+6.94%, +12.50%]`** on root and **`+5.05% [+2.13%, +8.01%]`** on exact word.
  - **`disjoint_style_50` (50 strictly disjoint affixed style words):**
    - **`suffix_only`:** **Root `45.9%` `[43.2%, 48.6%]`**, Affix active `52.9%` (bundle `37.3%`), **Exact-word `25.6%` `[23.1%, 28.2%]`**.
    - Beats `prefix_only` (`38.5%` root, `23.6%` exact) by **`+7.36% [+4.44%, +10.28%]`** on root; beats `mixed` (`43.0%` root, `25.3%` exact) by `+2.87% [0.00%, +5.51%]` on root.
  - **Scaling to 3 affixes:** In `suffix_only`, keeping the root at word onset keeps root accuracy flat/rising (`68.2% → 68.1% → 71.5%` in `context_primed`), whereas `prefix_only` pushes the root into word-final declination (`65.7% → 52.5% → 54.3%`; `41.9% → 32.6%` in `disjoint_style_50`).
- **Word-Final Syllable Weakness Confirmed (`results/e10/syll_pos_by_len.csv`, `syll_pos_final_vs_nonfinal_same_affix.csv`):**
  - Rotating the **exact same 8 affixes** across non-final and word-final suffix positions (4-6 syllable words, `room_10db`) confirmed that **word-final position is systematically weaker independent of affix identity**: pooled **`63.6%` final vs `70.5%` non-final (`Δ = -6.89% [-9.38%, -4.50%]`)**, with 7 of 8 affixes lower in final position (`na -16.9%`, `ki -10.7%`, `ma -10.2%`, `me -7.4%`, `ko -5.3%`).
  - In bare 3-syllable roots, Syll 3 (final) drops to **`29.5%`** vs Syll 1 **`42.1%`** (`Δ = -12.6% [-16.8%, -8.5%]`), and immediately rebounds to **`35.6%`** once a suffix shields it in 4-syllable words. Existing E1 carrier-level data matches (`18.2%` final vs `23.6%` non-final, `Δ = -5.4% [-10.2%, -0.5%]`).
  - **Slot-ordering implication:** Place high-information or acoustically weaker grammatical categories in **non-final suffix slots (Syll 4-5)**, and reserve the **word-final slot** for the most acoustically resilient (`ko` `86.1%`, `do` `74.8%`, `ma` `72.0%`) or most contextually predictable/optional marker.
- **Rejected alternatives:** `prefix_only` (severe root degradation under prefix stacking), `mixed` (trails `suffix_only` by `-9.7%` root / `-5.1%` exact in `context_primed`).


### D20 - Compounding: Head-Last, Max 2 Roots, Suffixes After the Whole Compound (SUPERSEDED)
- **Status:** **SUPERSEDED** (2026-12-06 - compounds dropped: with 787k 3-syllable CV roots, lexicon space is not the constraint, whereas 2-root compounds multiply error rates; replaced by redundancy / parallelism testing in E13)
- **Date:** 2026-12-06
- **Rule:**
  - Compounds combine at most **2 roots** in **head-last** order (`MODIFIER_ROOT + HEAD_ROOT`, `3 + 3 = 6` syllables before suffixation).
  - All suffixes attach **after the whole compound** (`ROOT_1 + ROOT_2 + [suffixes]`), never between the two roots.
- **E11 Compound Stress Evidence (`results/e11/e11_acoustics_contrasts.csv`, `e11_summary.csv`, `e11_pairwise.csv`):**
  - **Secondary stress `ˌ` (`primary_r1_sec_head`) rejected:** In Kokoro, `ˌ` gives **zero F0 boost** (`-0.12 st [-0.44, +0.15]`, `d = -0.06`) while stealing `-10.9 ms` (`d = -0.88`) and `-0.47 dB` (`d = -0.19`) from the head vowel, with no consistent ASR gain.
  - **`primary_r1_only` (`ˈ` on Root 1 syll 2):** Best in open-vocab `disjoint_style_50` (`42.6%` R1, `49.0%` R2, `87.3%` shield, `24.4%` exact; beats `head_only` by `+6.9% [+3.8%, +9.8%]` on R1).
  - **`primary_head_only` (`ˈ` on Head syll 2):** Best in `context_primed` (`30.1%` exact, `+4.8% [+2.2%, +7.5%]` over `r1_only`, `+4.1%` shield) and delivers a strong **`+2.17 st` (`d = +0.83`)** acoustic pitch boost on the head (`211.7 Hz` R1 / `216.0 Hz` Head).

### D21 - Obligatory Word-Final Category Suffix (No Dummy Shield)
- **Status:** **LOCKED** (designer-approved 2026-12-06)
- **Date:** 2026-12-06
- **Rule:** Every content word (noun, verb, or compound) ends with an **obligatory, semantically meaningful word-final category suffix** (noun role suffix on nouns; verb evidentiality suffix on verbs) - no semantically empty "dummy" shield. This both marks lexical/grammatical category and shields the final syllable of the root/head from word-final declination (E10 + E11: `+12.4% [+9.0%, +15.9%]` head-root gain in open-vocab `disjoint_style_50`).
- **Deployment note from E11:** Any Whisper context prompt must display **suffixed word forms as spoken** (clean-format priming), never bare unshielded roots (which caused shield accuracy to drop from `87.3%` to `63-67%`).

### D22 - Compound Stress: One Primary Stress on Root 1 Syllable 2 (SUPERSEDED)
- **Status:** **SUPERSEDED** (2026-12-06 - superseded alongside D20 as compounds are dropped; single-root D15 medial stress remains active)
- **Date:** 2026-12-06
- **Rule:** Compounds carry **exactly one primary stress `ˈ` on Root 1, syllable 2** (`CV-ˈCV-CV + CV-CV-CV + [suffixes]`). Secondary stress `ˌ` is **rejected** (E11 acoustics: `0` F0 boost `-0.12 st`, steals `-10.9 ms` `d = -0.88` and `-0.47 dB` from the head vowel).
- **Evidence (`results/e11/e11_summary.csv`, `e11_pairwise.csv`, `e11_acoustics_contrasts.csv`):** `primary_r1_only` ranked #1 in open-vocab `disjoint_style_50` (`42.6%` R1, `49.0%` R2, `87.3%` shield, `24.4%` exact; `+6.9% [+3.8%, +9.8%]` on R1 over `head_only`).

### D23 - Clause Syntax: SOV, Role Suffixes on Nouns, Sentence-Final Mood Particle
- **Status:** **LOCKED** (designer-specified 2026-12-06)
- **Date:** 2026-12-06
- **Rule:**
  - **Word order:** **SOV** (Subject-Object-Verb; head-final, harmonizing with head-last compounds D20 and suffix-only agglutination D19).
  - **Nouns:** Carry obligatory word-final **role suffixes** (D21).
  - **Verbs:** Carry obligatory word-final **evidentiality suffixes** (D21), distinct from noun role suffixes.
  - **Clauses:** End with a standalone **sentence-final mood particle** (monosyllabic `CV`).
  - Exact syllable inventories for (a) noun role suffixes, (b) verb evidentiality suffixes, and (c) mood particles are selected empirically via **E12**.


### D24 - Final-Slot Inventories (LOCKED - Stakes Allocation from E12-Deep)
- **Status:** **LOCKED** (designer-locked 2026-12-08)
- **Date:** 2026-12-06 (Updated by stakes)
- **Evidence (`results/e12/e12_stakes_allocation.csv`, `e12_deep_posA_324.csv`, `e12_deep_posB_324.csv`):**
  - Priority order by stakes (D26): **(1) 5 Evidential / Source suffixes** → **(2) Noun Role suffixes** → **(3) Sentence-Final Particles** (mood / engagement / conflict), allowing cross-position syllable reuse **only** where cross-position confusion is low (`<= 0.05` Jeffreys-smoothed) and never reusing a verb evidential CV as a sentence-final particle (avoiding adjacent `V-evid P` haplology in SOV).
  - **Primary allocation (`tau <= 0.05` Jeffreys $\alpha=0.5$, `acc >= 50%`, `worst_rx >= 25%`):**
    - **Tier 1 - 5 Evidential / Source Suffixes (Pos A, verb-final):** **`ko` (`84.6%`, worst `79.6%`), `ro` (`75.6%`, worst `70.4%`), `ki` (`68.5%`, worst `64.8%`), `no` (`68.5%`, worst `59.3%`), `ri` (`65.1%`, worst `61.1%`)**.
      - **Expected recovery:** **`72.5%` mean** (`72.0%` 4-Latin, `65.1%` min CV, **`59.3%` min worst-receiver across all 5**, max within-slot conf `0.0457`).
    - **Tier 2 - 4 Noun Role Suffixes (Pos A, noun-final, disjoint & conf `<= 0.025` vs Evidentials):** **`ga` (`ɡa`, `60.5%`, worst `27.8%`), `pa` (`57.4%`, worst `42.6%`), `ni` (`55.6%`, worst `50.0%`), `de` (`50.3%`, worst `29.6%`)**.
      - **Expected recovery:** **`55.9%` mean** (`59.8%` 4-Latin, `50.3%` min CV, max within-slot conf `0.0103`, max cross-evidential conf `0.0251`).
    - **Tier 3 - 8 Sentence-Final Particles (Pos B, with safe role reuse `ga, pa`; max cross-evidential conf `<= 0.028`):** **`ka` (`72.2%`), `ga`\* (`68.8%`), `da` (`67.3%`), `pa`\* (`66.7%`), `ma` (`66.1%`), `ya` (`ja`, `63.0%`), `shi` (`ʃi`, `61.7%`), `wa` (`61.1%`)** (`*` = safely reused from Noun Roles; strictly disjoint Pos B has 6 slots: `ka, da, ma, ya, shi, wa`, `65.2%` mean).
      - **Expected recovery:** **`65.9%` mean** (`70.6%` 4-Latin, `61.1%` min CV, max within-slot conf `0.0487`, max cross-evidential conf `0.0280`).
  - **Strict alternative (`tau <= 0.03`):** Tier 1 Evidentials (`ko, ro, ki, ri, ga`, `70.9%` mean, max conf `0.0162`), Tier 2 Roles (`mo, pa, ni, de`, `55.6%` mean), Tier 3 Particles (`mo*, da, pa*, ma, ya, shi`, `68.2%` mean, `mo` reused at `84.6%` Pos B).

### D25 - Lexical Redundancy / Parallelism: Distinct-Root Synonym Pairs (High-Stakes Tool Only)
- **Status:** **LOCKED** (designer-locked 2026-12-06)
- **Date:** 2026-12-06
- **Rule:** Distinct-root synonym pairs (`R_a-suf R_b-suf`, decoded with a pair lexicon where either root identifies the concept) are a **reliability tool for high-stakes concepts**, **not the default** lexical encoding (single shielded roots remain the default for normal speech).
- **Evidence (`results/e13/e13_summary.csv`, `e13_pairwise.csv`, 250-concept space, `room_10db`, disjoint style priming):**
  - **`distinct_pair` (`R_a-suf R_b-suf`):** **`81.8% [78.9%, 84.5%]`** all-6 concept accuracy (**`86.3%`** 4-Latin), `1.483 s/concept`, `3.931 bps` penalized IR.
  - **`repeated_twice` (`R_a-suf R_a-suf`):** `61.4% [58.1%, 64.7%]` all-6 (`69.3%` 4-Latin), `1.482 s/concept`, `2.655 bps` penalized IR.
  - **`single_shielded` (`R_a-suf`):** `57.0% [53.9%, 60.2%]` all-6 (`58.9%` 4-Latin), `0.804 s/concept`, `4.427 bps` penalized IR.
  - **Key finding:** At the **exact same duration** (`+0.001 s`), pairing two distinct roots beats repeating the same root by **`+20.3% [+16.8%, +23.7%]`** (`+1.273 bps` penalized IR) because uncorrelated roots avoid correlated voice/Whisper repair errors, and beats single shielded words by **`+24.8% [+21.2%, +28.3%]`**.

### D26 - Grammatical Categories: Five Source/Evidential Values + Engagement + Conflict (Self-Report Optional)
- **Status:** **LOCKED** (designer-locked 2026-12-06)
- **Date:** 2026-12-06
- **Rule:**
  - The core obligatory grammatical categories are:
    1. **Five source / evidentiality values** (highest stakes - allocated the highest-recovery final-slot syllables first).
    2. **Engagement** (addressee/interlocutor engagement status).
    3. **Conflict** (disagreement / contradiction / epistemic conflict marking).
  - **Self-report** is **optional** (not an obligatory grammatical slot).
  - Final-slot syllable allocation prioritizes by stakes: **five evidential values → noun roles → sentence-final particles**, allowing cross-position syllable reuse only where cross-position confusion is low (see D24, LOCKED).

### D27 - Standalone Repair/Ack Interjections: 3 Syllables Only (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Standalone interjections (`dariko, dariko.` repair; `nomaki.` ack; `pakino.` wait; `shinopa.` continue) are 3-syllable roots; 1-syllable standalone turns are rejected (E14: `30.1%` single / `51.4%` repeat vs `87.5%` / `98.6%` for 3-syllable).

### D28 - Validation Battery Verdict: Grammar Unchanged (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Full battery (`results/battery/battery_summary.md`, `17,712` trials) confirms no grammar change: phrase-level suffix agreement (`+9.8` to `+11.0` pts role recovery), doubled negation (`+9.7` to `+12.5` pts negation recovery), evidential allocation (`ko ro ki no ri`), 4-8 word phrases, joined spelling, and pair policy are all kept. Designer updates queued for verification: move `not` to isolated spare root (`gepena` / confirmation candidates) and comma before sentence-final particle.

### D29 - Hyphenated Style Is Ear-Side Prompt Option Only (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Written language stays joined (`root+suffix`). Hyphenated `root-suffix` formatting is an ear-side ASR prompt option only (battery paired role lift `+3.4` pts, everything else unchanged).

### D30 - Zero-Shot LLM Receiver Test Dropped (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Zero-shot 4-bit LLM receiver test dropped (measures an untrained model, not the acoustic channel); real LLM receiver test will run after the LoRA pilot.

### D31 - Confirmation Run: `not` Form and Particle Prominence (LOCKED)
- **Status:** **LOCKED** (2026-12-08 - pre-registered rules applied to `results/confirm/confirm_paired_bootstrap.csv`)
- **Rule:** Confirmation run completed (`33` sentences × `6` senders × `6` receivers, `room_10db`, hyphenated disjoint style prompt). Outcomes locked in D32 and D33.

### D32 - Sentence-Final Particle Prominence: Stress (`P1`), No Comma (LOCKED)
- **Status:** **LOCKED** (2026-12-08 - supersedes earlier chat note about comma)
- **Rule:** No comma before the sentence-final particle; written spelling stays unchanged (`... ka.`). In Kokoro phoneme strings ONLY, place a primary stress mark `ˈ` before the particle vowel (`kˈa, dˈa, mˈa, jˈa, ʃˈi, wˈa`).
- **Evidence (`results/confirm/confirm_paired_bootstrap.csv`):** `P1` stress lifted `particle_acc` by **`+9.6 pts [+4.0, +14.9]`** (`47.9% → 57.5%`), word accuracy `+0.6 pts`, cost `+0.04 s`. `P2` comma rejected (`+2.4 pts [-3.9, +9.3]`, n.s.).

### D33 - Negation Word: Keep `shoheme`; `gepena` Remains Spare Root (LOCKED)
- **Status:** **LOCKED** (2026-12-08 - supersedes earlier chat note about `gepena`)
- **Rule:** Keep `shoheme` as `not` (doubled before and after the verb). Neither confirmation candidate cleared the pre-registered `CI > 0` rule (`N1 lakushe`: `-0.6 pts [-9.6, +7.9]`; `N2 sochibu`: `+5.8 pts [-5.1, +16.0]`). `gepena` was untested and is not adopted (remains a spare root).

### D34-D40 - Gap Decisions (Delegated Defaults, No New Morphemes)
- **Status:** **LOCKED** (2026-12-08 - from `decision_register.md`; pilot v0.1 stays on frozen core, D36-D39 enter at corpus v1)
- **D34 Tense/aspect:** none. Time words (`now`, `before`, `after`, `soon`, `already`, `still`) as adverbs. The source suffix already carries when/how (`ko` now in context, `no` past record).
- **D35 Plural:** none. Numerals and quantity words (`all`, `some`, `many`, `few`, `none`) with role agreement.
- **D36 Possession:** the possessor noun precedes the head and takes the head's role suffix (agreement machinery, no new marker). Pairs always carry a comma, so no ambiguity. Added to corpus at v1, not in the pilot.
- **D37 Copula:** none. A modifier root may take a verb-class suffix and then means "be X" (zero-derivation, like NV roots), so the state carries its own source marking. Corpus v1.
- **D38 Embedding:** none. Reported speech is `duhisha` + a full quoted clause with its own source suffix; `ki` on the reporting verb. Uses agents' verbatim recall. Corpus v1.
- **D39 Comparison:** lexical only (`more`, `less`, `most`, `least` + modifier); the standard of comparison takes `de`. Corpus v1.
- **D40 Imperative:** none. `ya` covers requests.

### D41 - Evidential Precedence Order (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** When a fact is held in multiple stores, evidential precedence is **`ko > ki > no > ro > ri`** (conflict case unchanged: context & memory disagree on the same slot → assert context value with `ko` + `shi`).

### D42 - Held-Out Roots Evaluation with Mini-Glossary (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** `heldout_roots` prompts include an in-prompt mini-glossary (`Glossary: <root> = <gloss> (<class>)`) for held-out roots in both directions, plus 50 control items using training roots in the same format to separate glossary-following from memorization.

### D43 - Pilot A Model Choice (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Pilot A is a throwaway learnability pilot on `Qwen/Qwen3-4B` (same tokenizer family as Ternary Bonsai). Final production model will be chosen later via bake-off.

### D44 - Pilot Scope: Frozen Core Only (LOCKED)
- **Status:** **LOCKED** (2026-12-08)
- **Rule:** Pilot A uses the frozen core only (corpus v0.2). D36-D39 constructions and lowering `shi` rate (`<= 12%` target; currently ~23%) enter in corpus v1.

### D45 - Pilot A Learnability Verdict: Partial Pass (Core Grammar Learned; Denoise & In-Context Glossary Need Corpus Fixes)
- **Status:** **LOCKED** (2026-12-09)
- **Evidence (`results/pilot_a/eval_full.csv`, `learning_curve.csv`, `samples.jsonl`):**
  - **PASS (5/9 bars):** `con2gloss_exact` **94.5%** `[93.3%, 95.6%]` (≥90%), `dlg_d41_evid` **99.6%** (≥90%), `dlg_shi_prec` **97.9%** / `dlg_shi_rec` **99.5%** (≥85%), `dlg_ri_vs_ro` **100.0%** (≥75%), `replay_en` **99.9%** (+79.5 pts vs base, ≥−5 pts). Dialogue validator pass **100.0%**, interjections **100.0%**.
  - **NEAR-MISS (1/9):** `en2con_val_pass` **93.8%** `[92.5%, 95.0%]` (bar ≥95%, exact 89.5%, evid+part 95.5%).
  - **FAIL (3/9) - corpus/format causes, not language unlearnability:**
    - `heldout_denoise`: word acc **31.3%** vs identity **41.5%** (**−10.2 pts**, bar ≥+15 pts); model over-inserts pair commas and rewrites/substitutes roots instead of minimally repairing corrupted syllables.
    - `heldout_roots_new`: form **40.0%**, exact **0.0%** vs `heldout_roots_ctrl` **94.0%** (gap **54.0 pts**, bar ≤5 pts); model ignores the in-prompt `Glossary:` and outputs memorized training roots or English stems (`humanaga`), because training had zero glossary-conditioned examples.
- **Implication for corpus v1:** Language core (syntax, evidentials, `shi`, `ri` vs `ro`, dialogue) is fully learnable by a 4B QLoRA (~37k examples to plateau). Corpus v1 must add glossary-conditioned training examples, fix denoise training/corruption distribution, and add D36-D39 + lower `shi` (≤12%).
