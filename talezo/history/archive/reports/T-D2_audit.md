# Audit Report: Ticket T-D2 (Token Economy Benchmark on Qwen3.5 & Gemma 4)

**Verdict: PASS (Metrics Verified; Important `zuchema` Design Finding for Beta 1.7)**  
**Audited artifact:** `T-D2_tokens.json`  
**Cross-checked against:** `td1_td2_summary.md`, `T-D1_T-D2_verify.json`, `build_td1_td2_inputs.py`, `td1_td2_inputs.zip`

---

## 1. Automated Verification & Tokenizer Provenance

Executed directly on the workspace:

```bash
python3 tests/test_td1_td2_colab.py --verify-results \
  --td1 tests/reports/T-D1_acoustics.json \
  --td2 tests/reports/T-D2_tokens.json
```

- **Exit code:** `0` (`[PASS] verify_results`)
- **Runtime metadata:** `n_sentences: 200`, `smoke_test: false`, `transformers_version: "5.24.1"`.
- **Exact Tokenizer IDs verified (zero fallback to older model families):**
  - `qwen3_5`: **`Qwen/Qwen3.5-9B`** (`vocab_size: 248,077`, loaded on first attempt)
  - `gemma4`: **`google/gemma-4-12b-it`** (`vocab_size: 262,144`, loaded on first attempt)

---

## 2. Independent Arithmetic & Ratio Verification

All reported ratios in `T-D2_tokens.json` were recomputed from raw token totals (`standard_beta16`, `zuchema`, `difrasismo`, `english`, and `zuchema_compressible_paired`) and match to **4 decimal places**:

| Metric | Qwen3.5 (`Qwen/Qwen3.5-9B`) | Gemma 4 (`google/gemma-4-12b-it`) | Arithmetic Check |
|---|---:|---:|:---:|
| Standard Beta 1.6 (200 utt) | 3,845 tok (`19.225`/utt, `4.2022`/concept) | 3,646 tok (`18.230`/utt, `3.9847`/concept) | Exact |
| `zuchema` Compact (200 utt) | 3,973 tok (`19.865`/utt, `4.3421`/concept) | 3,694 tok (`18.470`/utt, `4.0372`/concept) | Exact |
| Difrasismo/Pair (40 utt) | 766 tok (`19.150`/utt, `4.2793`/concept) | 727 tok (`18.175`/utt, `4.0615`/concept) | Exact |
| English Reference (200 utt) | 2,799 tok (`13.995`/utt, `3.0590`/concept) | 2,771 tok (`13.855`/utt, `3.0284`/concept) | Exact |
| **Beta 1.6 / English Ratio** | **1.3737×** (`3845 / 2799`) | **1.3158×** (`3646 / 2771`) | Exact |
| **`zuchema` / Beta 1.6 Ratio** | **1.0333×** (`-3.33%` savings) | **1.0132×** (`-1.32%` savings) | Exact |
| **Paired Compressible (112 utt)** | 2,269 → 2,397 tok (**+128 tok, +1.14/utt, `-5.64%`**) | 2,131 → 2,179 tok (**+48 tok, +0.43/utt, `-2.25%`**) | Exact |
| **Difrasismo / Beta 1.6 (per-concept)** | **1.0183×** (`4.2793 / 4.2022`) | **1.0193×** (`4.0615 / 3.9847`) | Exact |
| **Difrasismo / English (per-concept)** | **1.3989×** (`4.2793 / 3.0590`) | **1.3411×** (`4.0615 / 3.0284`) | Exact |
| 93 CV Syllables (1-tok %) | `1.032` tok/syl (`96.8%` 1-tok) | `1.000` tok/syl (`100.0%` 1-tok) | Verified |
| 486 Roots (mean tok, ≤2-tok %) | `2.626` tok/root (`41.6%` ≤2-tok) | `2.500` tok/root (`51.0%` ≤2-tok) | Verified |

---

## 3. Root-Cause Analysis: Why `zuchema` Had Negative Savings (`-3.33%` / `-1.32%`)

Direct inspection of the 200-sentence input sample (`corpus_sample_200.jsonl` inside `td1_td2_inputs.zip`) explains the negative savings completely:

1. **Per-utterance declaration overhead exceeds single-clause suffix savings:**
   - In Beta 1.6 single-sentence mode, every compact utterance prepends the 3-syllable marker `zuchema ` (**+8 characters**, costing ~2.5-3 BPE tokens given the 486-root mean of `2.626` on Qwen3.5 and `2.500` on Gemma 4).
   - Across the **112 compressible sentences**, stripping redundant NP agreement endings (typically two 2-char suffixes like `-ga` and `-pa`, saving 4 chars) yields a **net character increase** on **83 of 112 sentences** (`+3.39` chars mean delta; only 23 sentences are shorter - specifically those that also elide a trailing `shoheme`, saving `-4` chars).
   - Result: on single-sentence utterances, `zuchema` adds **+1.14 tokens/sentence** on Qwen3.5 (`-5.64%` paired) and **+0.43 tokens/sentence** on Gemma 4 (`-2.25%` paired).
2. **Block-level / multi-turn amortization flips the sign to positive savings:**
   - Subtracting the ~2.5-3.0 token per-sentence `zuchema ` declaration overhead reveals that the compact payload *itself* saves roughly **1.4-2.1 tokens per compressible utterance (~7%-11%)**.
   - Therefore, `zuchema` is **economically counterproductive as a per-sentence prefix**, and only pays off as a **session/block-level register declaration** (declared once for a multi-turn or multi-clause block of `≥ 2` compressible clauses, where the ~3-token header amortizes to `< 1` token/clause).
3. **Minor caveat on the `difrasismo` subset (`n = 40`):**
   - `vocabulary_tokenization.n_seed_difrasismo` is **`2`** (meaning 38 of the 40 `difrasismo` rows are general `pair` constructions and only 2 contain the 3 seed difrasismos). Per-concept overhead vs Standard Beta 1.6 is minimal (`1.018×`-`1.019×`).

---

## 4. Actionable Recommendations for Beta 1.7 (`T-B3`)

1. **Upgrade `zuchema` to block/turn-scoped declaration (not per-utterance):** Specify in Beta 1.7 that `zuchema` opens a compact **block or multi-turn session** (amortizing its 2.5-3 token header across `N` clauses/turns) rather than being repeated on every single sentence, and optionally add a 1-syllable compact-block marker or reserve `zuchema` strictly for multi-clause payloads (`≥ 2` clauses or `≥ 3` elided endings/particles).
2. **Baseline token efficiency is healthy:** Standard Beta 1.6 sits at **`1.37×` English (Qwen3.5)** and **`1.32×` English (Gemma 4)** with **96.8%-100.0%** single-token coverage on the 93 CV syllables - strong efficiency for an unadapted conlang on modern BPE tokenizers.
