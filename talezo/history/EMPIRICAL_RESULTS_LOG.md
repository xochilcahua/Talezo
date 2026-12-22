# Consolidated empirical results log (`history/EMPIRICAL_RESULTS_LOG.md`)

Authoritative quantitative record of every completed experiment across the *Talking Sculptures* and **Talezo v1.0** engineering campaign. This log archives all headline numbers, confidence intervals, sample sizes, and architectural verdicts from retired audio, pilot, tokenizer, and corpus-curation experiments without storing raw audio. Supporting tables, figures, and scripts are in [`archive/`](archive/README.md). Section 8 lists detailed findings and caveats, and section 9 lists open questions.

---

## 1. Acoustic phonology and morphology experiments (`E0`-`E14`)

**Pipeline:** `Kokoro-82M` (direct-phoneme mode, 6-voice panel: `af_heart`, `am_michael`, `ef_dora`, `ff_siwis`, `if_sara`, `jf_alpha`) through `room_10db` (synthetic room reverb RT60 ~ 0.35 s, 300-3400 Hz bandpass, 10 dB SNR) into `mlx-whisper` `large-v3-turbo` forced to 6 languages (`en`, `es`, `fr`, `it`, `ja`, `zh`), plus a lexicon-constrained Viterbi decoder using `E1` confusion costs.

| Experiment | Scope | Key empirical finding | Architectural decision |
|---|---|---|---|
| **Audition (`E1`)** | `1,746` clips x 6 voices | Exotic phonemes (retroflex, dental fricatives, front-rounded and reduced vowels) collapsed under ASR; pitch arrows and `ː` were inert; stress `ˈ` must precede the vowel. | Locked 19C + 5V inventory (`D09`-`D10`); `E1` phoneme confusion cost matrix learned across 6 receivers. |
| **Grammar tournament** | 12 candidate syllable grammars | Open `CV` beat clustered and nasal-coda grammars on held-out words: **`73.1%` vs `66.8%`** (primed), **`25.0%` vs `16.0%`** (unprimed). | Pure open `CV` syllables, 93 legal (`yi`/`wu` dropped; `D13`). |
| **Priming effect** | Unprimed vs style vs context-primed | Unprimed `~24%`; 50-word style-only prompt `~46%`; context-primed prompt `~73%`. | Receiving agents prime ASR with style and predicted context words. |
| **Stress (`D15`)** | Syllable position acoustic analysis | 2nd-syllable stress is the only placement positive across duration, intensity, and pitch. Word-final syllables are `~7` points weaker. | Fixed penultimate stress on 3-syllable roots (`D15`). |
| **Affix position (`E10`)** | Suffix-only vs prefix-only vs mixed | Suffix-only protects root recognition by **`+8` to `+12` points** over prefix-only (context-primed). | Suffix-only agglutination (`D19`). |
| **Compounds (`E11`)** | Compound vs single root + suffix | Compounds require both roots right: exact accuracy **`~24%` vs `43%`**. | Compounding banned (`D20`/`D22` superseded). |
| **Final-slot inventory (`E12-Deep`)** | `324` trials per syllable per slot | Isolated `16` disjoint syllables with smoothed confusion `<= 0.05`. | Marker-disjoint roles (`ga/pa/ni/de`), evidentials (`ko/ro/ki/no/ri`), particles (`ka/da/ma/ya/shi/wa`) (`D24`). |
| **Pairs (`E13`)** | Distinct-root pair vs repeat vs single | Distinct-root pair identifies concept **`81.8%`** vs **`61.4%`** (repeated word) vs **`57.0%`** (single word); cost `+0.68 s`. | High-stakes pairs and *difrasismo* (`D25`, `D59`). |
| **Short turns (`E14`)** | 1-syl vs 3-syl standalone turns | 1-syllable standalone turns collapse (`30%`, Whisper decode failure); 3-syllable repeated forms reach **`98.6%`** (`1.83 s`). | 3-syllable standalone interjections (`D27`). |

---

## 2. Consolidated validation battery and confirmation run

### 2.1 Validation battery (`144` sentences + `20` single-negation variants x 6 senders x 6 receivers x 3 prompt styles)
- **Context-primed (upper bound):** word **`89.7%`**, root **`94.6%`**, role **`96.5%`**, source **`96.7%`**, particle **`97.2%`**, exact sentence **`79.8%`**, NP role recovery **`99.4%`**.
- **Style-only prompts (floor):** joined **`50.9%`** word / **`76.7%`** role; hyphenated **`51.4%`** word / **`80.1%`** role; exact sentence `~20%`.
- **Hyphenated vs. joined (paired, clustered by sentence):** role **`+3.3` pts** (95% CI `+1.9` to `+4.8`); word, root, source, particle, and exact were null, so written spelling stays joined (`D29`).
- **NP agreement lift (same NPs):** **`+10.5` pts** (joined), **`+8.2` pts** (hyphenated), **`+3.0` pts** (primed).
- **Doubled negation lift (13 paired sentences):** **`+10.3` pts** joined (CI `+3.6` to `+16.5`, significant), `+6.8` hyphenated, `+1.3` primed. False positive "not": `0.02%-0.23%`.
- **Error attribution:** `~35%` of words lose their root in style-only mode. Given a recovered root, noun role endings are right **`93%-98%`** and evidential endings **`82%-95%`** (main source confusions are semantically adjacent `ro`/`no` `12%` and `ki`/`ri` `14%`, confirming `D28`).
- **Receivers and voices (style-only word accuracy):** Best recognizers `es` (`~71%`) and `it` (`~70%`); `en`/`fr`/`zh` `~52%`; `ja` `8%-10%`. Best sender `if_sara` (`64%`); weakest `jf_alpha` (`32%`), `ff_siwis` (`38%`).
- **Rhythm metrics:** `6.45` voiced syllables/s (`4.86` with pauses), `%V = 58.5%`, `delta-C = 14.0 ms`, `nPVI-V = 36.7`, beat `2.84` at `4.3 Hz`.
- **Zero-shot LLM receiver (`Qwen3-4B`, `n = 100`):** `4%` exact, `3.7%` source (untrained baseline; dropped via `D30`).

### 2.2 Confirmation run (`33` sentences x 6 senders x 6 receivers, hyphenated style-only)
- **Stressed final particle (`P1`, adopted `D32`):** particle accuracy rose **`+9.6` pts** (`47.9%` to `57.5%`, CI `+4.0` to `+14.9`; `+11.1` outside Japanese), cost `0.04 s`.
- **Comma before particle (`P2`, rejected):** `+2.4` pts (CI `-3.9` to `+9.3`, non-significant), cost `~0.2 s`.
- **Replacement candidates for `shoheme` (`lakushe`, `sochibu`):** `-0.6` (`[-9.6, +7.9]`) and `+5.8` (`[-5.1, +16.0]`). Neither cleared the pre-registered threshold, so `shoheme` was retained (`D33`).

---

## 3. Pilot A and blind translation test (`Beta 0.1`-`Beta 1.1`)

- **Pilot A (`Qwen3-4B` LoRA, 2 epochs on Colab T4, ~10 h, frozen core v0.1):**
  - Learned: gloss exact **`94.5%`**, EN-to-conlang valid **`93.8%`** (CI `92.5-95.0`), exact **`89.5%`**, source and particle **`95.5%`**, dialogue validator **`100%`**, state-to-source **`99.6%`**, `shi` precision **`97.9%`** / recall **`99.5%`**, `ri` vs `ro` **`100%`**, interjections **`100%`**.
  - Exposed data defects fixed in later corpora: punctuation mismatch on ASR denoise (`31.3%` vs `41.5%` copy baseline) and `0%` on unseen glossary words (solved by training explicit glossary-reading examples, `D42`).
- **Blind translation test (Spec Beta 1.1, `40` items, fresh reader):** `33/40` clean, `5/40` flagged real spec gaps (fixed as `D52`-`D55`), `2/40` correct refusals, `0` invented roots.

---

## 4. Colab GPU acoustic confirmation and numeric base shootout (`T-D1`)

**Pipeline:** `hexgrad/Kokoro-82M` (`af_heart`, `am_michael`, `ef_dora`) through `room_10db` into `openai/whisper-large-v3-turbo` (`en`, `es`, `fr`, `it`, `ja`, `zh`), `smoke_test = false`.

### 4.1 Part A (`T-D1a`): post-battery roots and proposed 2-syllable names
| Subset | Items | Trials | Exact recovery | WER | CER | Action taken |
|---|---:|---:|---:|---:|---:|---|
| Post-battery roots | `90` | `1,620` | **`55.2%`** | `0.448` | `0.626` | Worst acoustic colliders (`shachoshu` `0.0%`, `hishodu` `16.7%`, plus `yuchogu` collision) pruned or replaced in v1.0. |
| Candidate 2-syl names | `30` | `540` | **`55.7%`** | `0.443` | `0.569` | 7 high-collision names (`nira`, `pemu`, `tivu`, `wera`, `palo`, `gori`, `kamo`) pruned; 30 acoustically separated names locked in Appendix A.4. |

### 4.2 Part B (`T-D1b`): spoken numeric base shootout (`D69`)
| Base arm | Trials | Exact recovery | BER | Mean dur (s) | Effective bps | Outcome |
|---|---:|---:|---:|---:|---:|---|
| `base16_roots` (3-syl hex roots) | `2,160` | **`58.5%`** | **`0.1243`** | `3.90` | **`3.61 bps`** | **WINNER** (`2.05x` faster throughput than Base-10; locked in `D69`) |
| `base10` (3-syl decimal roots) | `2,160` | `34.8%` | `0.2754` | `4.56` | `1.76 bps` | Retained for base-10 multipliers (`lifiko`, `moshufo`, `guwosi`) |
| `base16` (1-syl hex) | `2,160` | `12.7%` | `0.2699` | `1.89` | `1.41 bps` | Rejected for audio (1-syl Whisper collapse) |
| `base64_cv` (1-syl CV) | `2,160` | `3.5%` | `0.3601` | `1.61` | `0.43 bps` | Restricted strictly to clean text and `z64` crypto payloads |

- **GF checksum error catch rate (`4,320` trials):** **`99.4%`** on 1-syllable GF check trials; upgraded to 3-syllable **`GF(16)` (`x^4 + x + 1`, `0x13`)**, guaranteeing **100%** single-root substitution and adjacent-transposition detection.

---

## 5. Cloud GPU BPE token economy benchmark (`T-D2`)

Evaluated on `200` balanced utterances (`40` difrasismo/pair, `112` paired `zuchema`-compressible) using production tokenizers (`transformers 5.24.1`, zero fallback):

| Metric | `Qwen/Qwen3.5-9B` (vocab `248,077`) | `google/gemma-4-12b-it` (vocab `262,144`) |
|---|---:|---:|
| Standard Talezo (200 utt) | `3,845` tok (`19.225`/utt, `4.202`/concept) | `3,646` tok (`18.230`/utt, `3.985`/concept) |
| English reference (200 utt) | `2,799` tok (`13.995`/utt, `3.059`/concept) | `2,771` tok (`13.855`/utt, `3.028`/concept) |
| **Talezo / English ratio** | **`1.3737x`** | **`1.3158x`** |
| Per-utterance `zuchema` savings | **`-3.33%`** (paired `-5.64%`) | **`-1.32%`** (paired `-2.25%`) |
| Difrasismo / standard (per-concept) | `1.0183x` (`1.3989x` EN) | `1.0193x` (`1.3411x` EN) |
| 93 CV syllables (`1-token %`) | `1.032` tok/syl (**`96.8%`**) | `1.000` tok/syl (**`100.0%`**) |
| 486 roots (`<= 2-token %`) | `2.626` tok/root (`41.6%`) | `2.500` tok/root (`51.0%`) |

- **Architectural outcome.** Zero tokenizer surgery is required (`1.32x-1.37x` English out-of-the-box). Because per-utterance `zuchema` prefixing cost ~2.5-3 tokens and yielded negative savings, Talezo v1.0 adopted **block-scoped `zuchema;`** (`N >= 2` utterances per header), amortizing header overhead for positive net savings (~7%-11% on compressible clauses).

---

## 6. Wave 1 multi-model blind two-pass pragmatic audit (`T-C3d`)

- **Design:** `60` blinded multi-turn organic records across `18` candidate models audited independently by two frontier model families (Pass 1: Gemini Pro; Pass 2: Claude Opus 5.5).
- **Inter-rater agreement:** Pearson **`r = 0.853`**, exact 3-way verdict agreement `45/60` (`75.0%`), binary `DROP` agreement **`52/60` (`86.7%`)** (`26` Both KEEP, `8` Both DROP).
- **Top-tier gold models (combined mean >= 4.30, 0 DROP):**
  1. `claude_opus_5_5` (**`4.85`**, 4/4 Both KEEP)
  2. `claude_sonnet_5_5` (**`4.70`**, 4/4 Both KEEP)
  3. `gemini_neon` (**`4.65`**, 4/4 Both KEEP)
  4. `gemini_carbon` (**`4.62`**, 4/4 Both KEEP)
  5. `kimiko_3_1` (**`4.60`**, 3/3 Both KEEP)
  6. `glm` (**`4.33`**, 3/3 Both KEEP)
- **Bottom-tier dropped models (combined mean <= 3.00, high DROP):** `mistral_large_4` (`3.00`, 3/3 DROP), `step5_preview` (`2.87`), `minimax_3_1_flash` (`2.50`, 3/3 DROP), `flint` (`2.15`, 4/4 DROP), `nymotron_ultra_55_ob` (`1.90`, 1/1 DROP).

---

## 7. Talezo v1.0 curated organic 6-layer verification baseline (`488` dialogues, `3,963` utterances)

Verified via `env -u PYTHONPATH python3 evaluation/run_all_validators.py --input datasets/train_organic_curated.jsonl` (seed `42`), forming the frozen reference fingerprint in `evaluation/gold_baseline_v1_0.json`:

| Stage | Layer | Verdict | Verified metrics |
|---|---|---|---|
| **Layer 1** | Hard correctness | **PASS** | `3,963/3,963` (`100.00%`) parse, plausibility, lossless gloss round-trip, D63 genderless; `37/37` GF(16) hex PASS; `342/342` D75 backtick codes PASS; `0` speaker name mutations; `0` `M_PRED pa`; `0` English/OOV leaks. |
| **Layer 2** | Macro linguistic laws | **PASS** | `zipf_alpha = 1.5455`, `heaps_beta = 0.4176`, `menzerath_slope = -0.3936`, `mz_clustering_ratio = 1.2939` (`H_obs = 3.3519 b` vs `H_rand = 4.3370 b`). |
| **Layer 3** | Lexical richness | **PASS** | Bidirectional `MTLD = 28.9868`, `Yule's K = 184.7339`, `Distinct-1/2/3 = 0.0725 / 0.4344 / 0.7755`, `hapax_ratio = 0.3311`, active lexicon coverage **`475/497` (`95.57%`)**. |
| **Layer 4** | Stylometry and degeneration | **PASS** | `cosine_delta = 0.0000`, `JSD(ev/pt/cl) = 0.0000/0.0000/0.0000`, `zlib CR = 0.2022`, `NCD = 0.0379`, `Self-BLEU-4 = 0.1195`. |
| **Layer 5** | Discourse and coherence | **PASS** | Barzilay-Lapata `entity_grid_continuity = 0.3549`, TAACO `adjacent_turn_overlap = 0.1899`, `ma` Q&A adjacency **`0.9949` (`391/393`)**, deictic pronoun-echo **`0.0179` (`4/223`)**. |
| **Layer 6** | Register and anti-translationese | **PASS** | `native_feature_density = 0.5791`, `non_ko_evidential_pct = 30.68%`, `shi_statement_pct = 2.55%`, `parse_skeleton_entropy = 10.5289 bits`, bare `sov_rigidity_pct = 8.33%`, 14-genre `register_separation_score = 0.1094`. |

### Additional v1.0 integrity metrics
- **Lexicon examples (`validator.py --check-dict-examples`):** **`497/497` PASS** (`100%`).
- **Multilingual CSV completeness:** **`5,964/5,964`** translation cells populated across 6 languages (`0` empty).
- **Rosetta Stone (`ROSETTA_STONE_6lang.md`):** **`27/27`** entries (`45/45` Talezo utterances) PASS.
- **D75 Phonetic Alphabet (`PHONETIC_ALPHABET_26`):** `26` existing roots, `min_E1 = 4.650`, `mean_E1 = 5.814`, strictly disjoint from `HEX_DIGITS_16` (`min_E1_to_hex = 2.975`).
- **Unit and acceptance tests:** `53/53` PASS (`test_validation_suite.py`) and `15/15` PASS (`test_corpus_acceptance.py`).

---

## 8. Detailed findings and caveats

Tables for this section are in `archive/results/`. Accuracies are through `room_10db` unless noted.

### 8.1 Sound inventory and syllable grammar

- **Phoneme audition.** Of 58 consonants, 13 reached tier 1, 10 tier 2, and 35 tier 3. Of 31 vowels, 3 reached tier 1, 6 tier 2, and 22 tier 3. A stress mark placed before a consonant makes Kokoro invent a leading vowel, so it must precede the vowel.
- **`E0`, real-word ceiling by receiver:** `it` 100%, `es` 98%, `en` 96%, `fr` 82%, `ja` 72%, `zh` 58%. The pre-registered floor of 55.1% was later dropped in favour of paired confidence intervals.
- **Japanese collapse was an artefact.** Japanese accuracy was near 0% because the prompt and decoder used Latin script. Katakana prompts restored it to 82.8% on clean audio and 71.1% in the room.
- **Syllable tournament, held-out words:**

| Grammar | Accuracy, primed | Accuracy, unprimed | Penalized information rate, primed |
|---|---:|---:|---:|
| Open `CV` | 73.1% | 25.0% | 8.490 bps |
| `CL` onset plus nasal coda | 66.8% | 16.0% | 7.856 bps |
| `C` onset plus nasal coda | 59.0% | 11.5% | 7.148 bps |

- **Margin of open `CV` over the runner-up:** +6.38 points primed (95% CI 4.33 to 8.32) and +8.93 unprimed (7.15 to 10.69).
- **Style priming.** With 0, 20, 50, and 100 sample words that do not include the target, accuracy was 24.2%, 43.2%, 45.7%, and 45.5%. The gain levels off at about 50 words.
- **Banned syllables.** `yi` was recovered 5.6% of the time and `wu` 8.3%, against a median of 20.8%.
- **`E3`, vowel sequences:** 0 of 25 were admitted.
- **`E4`, consonant junctions:** 86 of 99 were banned. The cut-off was a mean error above 0.70, which departs from the pre-registration. Nasal plus cluster junctions scored 0.475 to 0.691.

### 8.2 Rhythm, stress, speed, and phrasing

- **`E5`, rhythm of open `CV`:** %V 60.0, delta-C 13.98 ms, nPVI-V 40.36, and a modulation peak at 5.22 Hz.
- **`E6`, stress position:** medial stress gave 45.65% accuracy, final 41.11%, and initial 36.30%. Medial stress was the only position positive on all three cues: +2.45 ms, +1.57 dB, and +1.61 semitones.
- **`E7`, speaking rate** (tested on `CL` onset plus nasal coda):

| Speed | Accuracy | Information rate |
|---|---:|---:|
| 0.8x | 72.3% | 8.14 bps |
| 1.0x | 68.8% | 9.73 bps |
| 1.2x | 58.1% | 9.52 bps |
| 1.4x | 30.7% | 6.42 bps |

- **`E8`, phrasing.** Semicolon-separated phrases of 8 words gave 71.6%, and phrases of 4 words gave 73.8%. At 5 dB, semicolons gave 56.1% against 43.4% without punctuation.
- **`E9`, early token probe.** Two-syllable words cost 2.636 tokens on Qwen3-8B and 2.360 on Gemma-4-E4B. Single-letter spellings (`c`, `x`, `q`) cost more, at 2.770 and 2.506. This supported the `ch` and `sh` spellings.

### 8.3 Endings, compounds, and short turns

- **`E10`, root accuracy when primed:** 69.3% with suffixes, 57.5% with prefixes, and 59.6% mixed. The final slot is 6.89 points weaker than others (95% CI 4.50 to 9.38).
- **`E11`, compounds.** Secondary stress was rejected. With stress on the first root only, the two roots were recovered 42.6% and 49.0% of the time, and both together 24.4%.
- **`E12`, recovery of each marker:**

| Set | Recovery |
|---|---|
| Evidentials | `ko` 84.6%, `ro` 75.6%, `ki` 68.5%, `no` 68.5%, `ri` 65.1% |
| Roles | `ga` 60.5%, `pa` 57.4%, `ni` 55.6%, `de` 50.3% |
| Particles | `ka` 72.2%, `da` 67.3%, `ma` 66.1%, `ya` 63.0%, `shi` 61.7%, `wa` 61.1% |

- **`E13`, pairs:** +20.3 points over saying one word twice (95% CI 16.8 to 23.7).
- **`E14`, standalone turns:** one syllable scored 30.1% said once and 51.4% repeated. Three syllables scored 87.5% and 98.6%.

### 8.4 Caveats on the sentence experiments

- `shoheme` ("not") itself is heard only about 60% of the time with style priming. In 26% to 34% of doubled negations, neither copy is heard.
- The final particle is right about 70% of the time with style priming.
- Stressing the final particle may weaken "not": the estimate was -5.8 points (95% CI -12.8 to +1.1). This is not significant, but worth watching.

### 8.5 Early corpora and Pilot A

- **Corpus v0 and v0.1 reviews** found 59 held-out roots leaked into training data, 92 faulty denoise targets, and 10% duplicates.
- **Corpus v0.1 against the v1 acceptance checks.** It failed all eight. Corpus v1 then passed:

| Measure | Corpus v0.1 | Corpus v1 |
|---|---:|---:|
| Grammar valid | 92.91% | 100% |
| State-to-source correct | 82.08% | 100% |
| Plausible | 15.43% | 100% |
| Coherent question-answer pairs | 1 of 347 | 2,196 of 2,196 |
| Statements marked `shi` | 23.0% | 12.03% |
| Active vocabulary | 66.46% | 83.54% |
| English with prompt artefacts | 47.51% | 0.04% |

- **Pilot A limits.** Test items came from the same simulator and rules as the training data, so high scores show learnability rather than open-ended skill. Sentence form was right for 94% of control roots but 40% of unseen roots, and no unseen root gave an exact match. Replay accuracy was 99.9%. The learning curve is in `archive/results/pilot_a/learning_curve.csv`.
- **Blind translation test.** The reader flagged items 10, 24, 33, 34, and 35. The test ran inside the project, so other files may have been visible to the reader. The checker of the time flagged 17 of 40 answers.

### 8.6 Acoustic benchmark (`T-D1`)

- **Weakest roots:**

| Recovery | Roots |
|---|---|
| 0.0% | `shachoshu` |
| 16.7% | `hishodu`, `zuchema`, `tohinu` |
| 22.2% | `yepugu`, `chadeche`, `yegeye` |
| 27.8% | `chobala`, `sezoche` |
| 33.3% | `yuwehi` |
| 38.9% | `chasude`, `wivoga`, `chashuma`, `gedavu`, `sochibu` |

- **Only three roots were replaced:** `shachoshu`, `hishodu`, and `yuchogu`. The others are still in v1.0 and remain the weakest words to say aloud.
- `yuchogu` was heard as `yushapu` in 16.7% of trials.
- **Names:** best were `mira` 100%, `leko` 88.9%, and `zori`, `kelo`, `yoma`, and `dola` at 83.3%. Then came `lida` 77.8%, `fani` and `vomi` 72.2%, and `tano` 66.7%. `rafo` and `hira` reached only 33.3%.
- **Checksum effect.** Adding a one-syllable check cut `base10` from 45.4% to 24.2%. Adding a three-syllable check left hex roots unharmed (57.7% to 59.3%).
- **The notebook recommends `base10` by mistake.** Its code left three-syllable hex roots out of the candidates. Hex roots won on every measure, which is the basis of `D69`.
- Results were not saved per receiver, so failures by language cannot be separated.

### 8.7 Token benchmark (`T-D2`)

- On 112 paired sentences, `zuchema` on each sentence added 1.14 tokens on Qwen3.5 and 0.43 on Gemma 4.
- The 7% to 11% saving for block use is an estimate from removing the header cost. It was not measured directly.
- Only 2 of the 40 difrasismo rows used a seed difrasismo. The rest were ordinary pairs.

### 8.8 Organic collection and blind audit

- **Pilot (`T-C3a`):** 24 of 36 records and 171 of 178 utterances (96.07%) were clean. `gemini_hydrogen` was weakest at 69.2%, and `ko` was overused.
- **Wave 1 filter (`T-C3c`):** 207 of 230 records were clean.
- **Wave 1 merge:** 148 records, 1,035 utterances, and 2,114 chat rows from 12 models.
- **Middle group in the audit (`T-C3d`):** `inkling` 4.00, `claude_haiku_5_5` 3.70, `bigpickle` 3.65, `muse_ember_1_1` 3.57, `iceman` 3.40, `deepseek_v4_1` 3.40, and `gemini_hydrogen` 3.20.
- **Audit limits.** Each model had 1 to 4 sampled records. Claude Opus 5.5 was the second auditor and also scored its own four records.
- **Errors that the validator cannot see:** near-miss names, reversed order of `bozugo` and `fagofa`, wrong pronoun perspective, `zirulopa` used for the doer, speakers naming themselves, wrong evidential for one's own state, and English glosses that add meaning.

### 8.9 Acoustic distance in v1.0, under both cost models

Computed with `tooling/self_tests/test_acoustic_separation.py`. Published `min_E1` values use the feature model.

| Measure | Feature model | Measured matrix |
|---|---:|---:|
| Smallest root-to-root distance | 1.7500 | 1.5544 |
| Median nearest neighbour | 2.7000 | 2.6446 |
| High-risk pairs (safety-critical) | 74 (49) | 85 (53) |
| Smallest name-to-root distance | 2.0000 | 1.4719 |
| Smallest name-to-name distance | 1.3000 | 0.8738 |
| `talezo` | 2.7000 | 2.5019 |
| `fehufu` | 2.1250 | 2.7025 |

The checksum caught all 82,500 tested substitutions and all 4,423 tested swaps.

---

## 9. Open questions

- **Installation loop design (`T-D4`)** was planned and not done. **`T-D3`** was skipped.
- The weak roots and the two weak names in section 8.6 have not been retested.
- Block-scoped `zuchema` savings have not been measured directly.
