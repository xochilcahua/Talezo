# Audit Report: Ticket T-D1 (Colab GPU Acoustic Confirmation & Numeric Base Shootout)

**Verdict: PASS (with Architectural Override & Beta 1.7 Action Items)**  
**Audited artifact:** `T-D1_acoustics.json`  
**Cross-checked against:** `T-D1_e1_precheck.json`, `td1_td2_summary.md`, `T-D1_T-D2_verify.json`, `td1_td2_unified_colab.ipynb`, `dictionary_v2.csv`  
**Pipeline:** `hexgrad/Kokoro-82M (af_heart, am_michael, ef_dora)` → `room_10db` → `openai/whisper-large-v3-turbo` (`en, es, fr, it, ja, zh`), `smoke_test: false`.

---

## 1. Automated Verification

Executed directly on the workspace:

```bash
python3 tests/test_td1_td2_colab.py --verify-results \
  --td1 tests/reports/T-D1_acoustics.json \
  --td2 tests/reports/T-D2_tokens.json
```

- **Exit code:** `0` (`[PASS] verify_results`)
- **Coverage confirmed:** 90/90 post-battery roots (`1,620` trials = 90 × 3 senders × 6 receivers), 30/30 proposed 2-syllable names (`540` trials = 30 × 18), 30/30 empirical risk pairs, and 4 numeric base arms (`2,160` trials each = 60 numbers × 2 checksum modes × 18; `4,320` total checksum trials).

---

## 2. Part A Deep-Dive: Post-Battery Roots & Proposed 2-Syllable Names

### 2.1 Overall & Safety-Critical Summary
- **Post-battery roots (90 words, 1,620 trials):** `55.2%` exact recovery (`WER 0.448`, `CER 0.626`).
  - Safety-critical subset (31 roots): `56.1%` mean recovery vs non-safety (59 roots): `54.7%`.
- **Proposed 2-syllable names (30 names, 540 trials):** `55.7%` exact recovery (`WER 0.443`, `CER 0.569`).

### 2.2 Per-Receiver Observability Gap & Latin-Script Pigeonhole Proof
- **Schema gap (non-blocking finding):** `td1_td2_unified_colab.ipynb` Cell 7 aggregated `per_root` and `per_name` across all 18 trials (3 senders × 6 receivers) without serializing per-receiver (`en, es, fr, it, ja, zh`) or per-sender breakdowns into `T-D1_acoustics.json`.
- **Expected CJK drag:** In the prior unprimed `joined` battery (`metrics_by_receiver.csv`), `ja` (`47.4%` root accuracy) and `zh` (`54.5%`) trailed `es` (`76.2%`) and `it` (`76.6%`) by ~22-29 percentage points. Because Part A evaluates isolated unprimed words, `ja`/`zh` almost certainly pull down the 6-receiver average.
- **Mathematical proof of true cross-receiver failures:** `ja` + `zh` account for only **6 of 18 trials (33.3%)** per word. Any word with recovery `< 66.7%` (`< 12/18`) *must* fail on Latin-script receivers (`en/es/fr/it`, 12 trials); any word with recovery `≤ 33.3%` (`≤ 6/18`) fails on **at least 50%-100% of Latin-script trials**:
  - `≥ 66.7%` (`12-18/18`): `32/90` roots (could be 100% on `en/es/fr/it`)
  - `50.0%-66.6%` (`9-11/18`): `24/90` roots
  - `33.3%-49.9%` (`6-8/18`): `25/90` roots
  - `< 33.3%` (`0-5/18`, **>58% Latin-script failure**): `9/90` roots

### 2.3 Worst-Performing Post-Battery Roots (Flagged for Beta 1.7 Replacement/Review)

| Root | Recovery (n/18) | CER | Safety-Critical | Status | Type & Definition | Top Empirical Confusions |
|---|---:|---:|:---:|---|---|---|
| **`shachoshu`** | **0.0%** (0/18) | 0.889 | No | Beta 1.1 | `N` connected account / story | `zorosho` (5), `kovefu` (1), `nocharu` (1) |
| **`hishodu`** | **16.7%** (3/18) | 0.750 | **YES** | Beta 1.6 | `V` delegate bounded work | `bekoru` (2), `fushelu` (2), `cheyuro` (2) |
| **`zuchema`** | **16.7%** (3/18) | 0.713 | **YES** | Beta 1.6 | `F` compact-mode register marker | `kamo` (3), `zofave` (2), `gozuma` (2) |
| **`tohinu`** | **16.7%** (3/18) | 0.704 | No | Beta 1.3 | `N` shared comfortable silence | `buyulo` (3), `showino` (3), `cheyuro` (1) |
| `yepugu` | 22.2% (4/18) | 0.870 | No | Beta 1.3 | `N` context-window horizon | `shafegu` (3), `bevuke` (3), `bozugo` (2) |
| `chadeche` | 22.2% (4/18) | 0.852 | No | Beta 1.1 | `N` ground / cause / reason | `shunidu` (2), `shipitu` (1), `sezoche` (1) |
| `yegeye` | 22.2% (4/18) | 0.741 | No | Beta 1.1 | `V` hold / possess / contain | `chogoya` (3), `zechile` (3), `lufopi` (2) |
| `chobala` | 27.8% (5/18) | 0.870 | No | Beta 1.1 | `N` difficulty / obstacle | `chivibo` (6), `shidami` (2), `shoyubi` (2) |
| `sezoche` | 27.8% (5/18) | 0.768 | No | Beta 1.5 | `M` female biological sex | `chadeche` (2), `seto` (2), `zisafu` (1) |
| **`yuwehi`** | **33.3%** (6/18) | 0.694 | **YES** | Beta 1.3 | `N` hearsay-derived confidence | `bayobe` (3), `churuse` (1), `bevuke` (1) |
| **`chasude`** | **38.9%** (7/18) | 0.852 | **YES** | Beta 1.6 | `M` blocked on dependency | `yahuchi` (3), `chularo` (1), `sikuze` (1) |
| **`wivoga`** | **38.9%** (7/18) | 0.759 | **YES** | Beta 1.6 | `N` owner / final authority | `lufopi` (5), `gowiba` (1), `weveyo` (1) |
| **`chashuma`** | **38.9%** (7/18) | 0.694 | **YES** | Beta 1.5 | `V` yield turn budget | `yelima` (3), `tusiye` (2), `hufoha` (1) |
| **`gedavu`** | **38.9%** (7/18) | 0.676 | **YES** | Beta 1.4 | `V` decrypt ciphertext | `kishabi` (2), `chegepo` (1), `nidaza` (1) |

- **Empirical risk-pair confusions (`top_30_risk_pairs_empirical`):** Only 4 of the 30 pre-flagged E1 risk pairs showed non-zero direct mutual confusion empirically:
  1. `yuchogu` (33.3%) → `yushapu` (83.3%): **16.7%** (3/18) - **both safety-critical**!
  2. `bihachu` (66.7%) → `biniche` (44.4%): **11.1%** (2/18) - `bihachu` safety-critical.
  3. `wetofa` (44.4%) → `wivoga` (38.9%): **11.1%** (2/18) - `wivoga` safety-critical.
  4. `mudohu` (11.1%) → `mudeyo` (44.4%) and `yegolu` (33.3%) → `kicholu` (44.4%): **5.6%** (1/18) each.
- **Note on `sochibu` (38.9%):** Decoded as `chivibo` in **11/18** trials (61.1%), indicating a strong Whisper/E1 attractor alongside `chobala` → `chivibo` (6/18) and `tivu` → `chivibo` (11/18).

### 2.4 Worst-Performing Proposed 2-Syllable Names

| Name | Recovery (n/18) | CER | Min E1 to Lexicon (Peer) | Top Empirical Confusions | Diagnosis |
|---|---:|---:|---|---|---|
| **`nira`** | **0.0%** (0/18) | 0.542 | 2.118 (`neruda`) | **`mira` (18/18)** | Catastrophic peer collision (`e1(mira, nira) = 0.499`); `mira` scored 100% (18/18). **Drop `nira`.** |
| **`pemu`** | **16.7%** (3/18) | 0.889 | 2.295 (`fachemu`) | `fuvime` (2), `palo` (2), `pugule` (1) | Fails across Latin-script receivers. **Drop.** |
| **`tivu`** | **16.7%** (3/18) | 0.819 | 1.583 (`tivaru`) | **`chivibo` (11/18)**, `tano` (1) | Strong attractor collapse into `chivibo`. **Drop.** |
| **`wera`** | **22.2%** (4/18) | 0.861 | 2.378 (`verashu`) | `megiha` (2), `bipame` (1) | Fails across Latin-script receivers. **Drop.** |
| **`palo`** | **22.2%** (4/18) | 0.708 | 2.130 (`polipo`) | `muhebi` (3), `geraza` (3), `felo` (3) | Collides with peer `felo` + roots. **Drop.** |
| `rafo` | 33.3% (6/18) | 0.833 | 2.228 (`rofako`) | `gasazi` (2), `gabuye` (2), `furafe` (2) | Weak acoustic survival. |
| `hira` | 33.3% (6/18) | 0.625 | 2.342 (`hizula`) | `tivu` (4), `kidire` (3), `sava` (3) | Collides with `tivu` / `sava`. |

- **Top-performing names (safe to keep for Beta 1.7):** `mira` (100%), `leko` (88.9%), `zori` (83.3%), `kelo` (83.3%), `yoma` (83.3%), `dola` (83.3%), `lida` (77.8%), `fani` (72.2%), `vomi` (72.2%), `tano` (66.7%). (Note: `gori` → `zori` 5/18 and `kamo` → `kelo` 5/18, so prune `gori` and `kamo` if keeping `zori` and `kelo`.)

---

## 3. Part B Deep-Dive: Numeric Base Shootout & Recommendation Bug

| Base Arm | Trials | Exact Recovery | Recovery (No Chk / With Chk) | BER | Mean Dur (s) | Effective bps |
|---|---:|---:|---|---:|---:|---:|
| `base10` (3-syl roots + 1-syl chk) | 2,160 | 34.8% | 45.4% / **24.2%** | 0.2754 | 4.56 | 1.76 |
| `base16` (1-syl CV) | 2,160 | 12.7% | 12.0% / 13.3% | 0.2699 | 1.89 | 1.41 |
| **`base16_roots` (3-syl hex roots)** | **2,160** | **58.5%** | **57.7% / 59.3%** | **0.1243** | **3.90** | **3.61** |
| `base64_cv` (1-syl CV) | 2,160 | 3.5% | 3.3% / 3.7% | 0.3601 | 1.61 | 0.43 |

### Key Analytical Findings
1. **`base16_roots` decisively beat all 3 primary arms on every metric:**
   - **2.05×** the effective throughput of `base10` (`3.61` vs `1.76 bps`), **2.56×** `base16`, and **8.40×** `base64_cv`.
   - **58.5%** exact number recovery (`0.1243` BER) vs `base10` (`34.8%`, `0.2754` BER), while speaking **14.4% faster** (`3.90s` vs `4.56s`, because 16-bit needs 4 hex roots vs 5 decimal roots and 32-bit needs 8 vs 10).
   - 1-syllable CV alphabets (`base16` 12.7%, `base64_cv` 3.5%) collapse under Whisper + `room_10db` because isolated CV syllables lack multi-syllable phonetic redundancy.
2. **Why the automated recommendation picked `"base10"` instead of `"base16_roots"`:**
   - In `td1_td2_unified_colab.ipynb` Cell 7, `cand_bases = ["base10", "base16", "base64_cv"]` **hardcoded `base16_roots` out of eligibility** to satisfy the schema enum `ALLOWED_NUMERIC_BASES` in `test_td1_td2_colab.py` (`{"base10", "base16", "base64_cv", "hybrid_base16_base64_cv"}`).
   - Because none of the 3 primary arms reached the `>= 0.70` viability bar, `viable` fell back to all 3 primary arms and selected `base10` by `bps * exact_recovery` (`0.6120` vs `base16` `0.1789` vs `base64_cv` `0.0151`), even though `base16_roots` scored **`2.1108`** (3.45× higher than `base10`) and is explicitly cited in `recommendation.rationale`.
3. **Why `base10` degraded sharply with checksum (`45.4%` → `24.2%`) while `base16_roots` did not (`57.7%` → `59.3%`):**
   - In Cell 3 (`encode_number_arm`), `base10` appended a **1-syllable** GF(16) checksum syllable (`BASE16_SYLS_16[chk]`) onto 3-syllable decimal roots, creating a weak 1-syllable link that Whisper frequently corrupted.
   - `base16_roots` appended a **3-syllable** GF(16) checksum root (`BASE16_ROOTS_16[chk]`), achieving **100.0% checksum catch rate** across all 440 Whisper errors (`216` in 16-bit, `224` in 32-bit) with *zero* recovery penalty!
4. **Overall 1-syllable GF checksum performance:** `99.35%` (`99.4%`) real acoustic error catch rate across `4,320` trials (`100.0%` on `base10` and `base16_roots`, `97.5%-99.0%` on `base16`, `99.4%-99.6%` on `base64_cv`), with `100.0%` theoretical single-syllable detection.

---

## 4. Actionable Recommendations for Beta 1.7 (`T-B3`)

1. **Adopt `base16_roots` (3-syllable hex roots + 3-syllable GF(16) checksum root)** for spoken high-reliability numbers (override the schema-constrained `base10` string). Reserve 1-syllable CV encodings (`base16`/`base64_cv`) strictly for clean text channels, never spoken `room_10db`.
2. **Replace or re-coin failing safety-critical roots:** Priority 1: **`hishodu`** (16.7%, V "delegate") and **`shachoshu`** (0.0%, N "story"). Evaluate **`zuchema`** (16.7%; lower urgency only if strictly text-only), **`yuwehi`** (33.3%), and the `yuchogu`/`yushapu` pair (16.7% safety-to-safety confusion).
3. **Prune the 2-syllable name pool:** Remove `nira` (0%, 100% collision with `mira`), `pemu` (16.7%), `tivu` (16.7%), `wera` (22.2%), `palo` (22.2%), plus peer-colliders `gori` and `kamo`. Keep the top-performing ≥66.7% cohort (`mira`, `leko`, `zori`, `kelo`, `yoma`, `dola`, `lida`, `fani`, `vomi`, `tano`).
4. **Add per-receiver (`en/es/fr/it/ja/zh`) serialization** to any future acoustic rerun so CJK vs Latin-script failure modes are directly inspectable.
