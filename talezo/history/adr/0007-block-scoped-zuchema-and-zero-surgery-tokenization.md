# ADR 0007: Block-scoped `zuchema;` compact register and zero-surgery tokenization

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-12 (D66) to 2026-12-14 (upgraded to block-scoped via `T-D2`)
- **Decisions covered (D-IDs):** `D66`

## Context and problem statement

Multi-agent research showed that 32% of agent-proposed conlangs sought token efficiency on text channels. Talezo's acoustic noise-guarding mechanisms (repeating 2-character role endings across every modifier in an NP and doubling `shoheme` around negated verbs) are essential in a reverberant gallery room (`+8` to `+10.5` pts lift), yet redundant on clean digital text channels. Meanwhile, standard BPE tokenizers were untested on Talezo. It was unknown whether custom tokenizer surgery (adding Talezo tokens to base model embeddings) would be necessary, or whether per-sentence `zuchema` declarations actually saved tokens.

## Decision drivers

1. Measure real BPE token counts on modern target tokenizers (`Qwen/Qwen3.5-9B`, `google/gemma-4-12b-it`) rather than guessing from character counts.
2. Keep any text-channel compression explicitly declared, 100% human- and machine-legible, and losslessly reversible back to canonical Talezo.
3. Avoid destructive tokenizer or embedding surgery unless forced by severe token inflation.

## Considered options

1. **Custom tokenizer vocabulary expansion (embedding surgery).** Risks destabilizing base-model capabilities and complicates portability across model families.
2. **Per-utterance `zuchema <clause>.` compact prefix (initial Beta 1.6 design).** Tested directly in `T-D2`.
3. **Zero-surgery standard BPE plus block-scoped `zuchema; <utt1>. <utt2>. ... <uttN>.` (`N >= 2`).** Amortizes the `zuchema;` header across an entire multi-utterance block while keeping standard tokenization untouched.

## Decision outcome

Chosen option: **Option 3 (zero-surgery BPE and block-scoped `zuchema;`)**, directly driven by `T-D2` empirical data (`200` utterances, `112` paired compressible):

- **Zero tokenizer surgery validated.** Out-of-the-box BPE efficiency is already strong:
  - `Qwen/Qwen3.5-9B`: **`1.3737x`** English (`19.225` vs `13.995` tok/utt; **`96.8%`** of the 93 CV syllables are single tokens; mean `2.626` tok/root).
  - `google/gemma-4-12b-it`: **`1.3158x`** English (`18.230` vs `13.855` tok/utt; **`100.0%`** of the 93 CV syllables are single tokens; mean `2.500` tok/root).
- **Per-sentence `zuchema` refuted; block-scoped `zuchema;` adopted.**
  - In `T-D2`, repeating the 3-syllable header `zuchema ` (~2.5-3 tokens) on every individual sentence caused **negative** token savings: **`-3.33%`** overall (`-5.64%` paired) on Qwen3.5 and **`-1.32%`** overall (`-2.25%` paired) on Gemma 4.
  - Subtracting the per-sentence header showed that the compact payload itself saves `~1.4-2.1` tokens (`~7%-11%`) per compressible utterance.
  - Therefore, Talezo v1.0 upgrades `zuchema;` to a **block-scoped header** covering `N >= 2` period-terminated utterances (`zuchema; <utt1>. <utt2>. ...`). It drops pre-head modifier role endings and trailing `shoheme` while preserving 100% lossless round-trip expansion (single-utterance `zuchema <clause>.` remains syntactically valid for backwards compatibility).

## Consequences

- **Positive.** Zero model-embedding surgery is required across Qwen3.5, Gemma 4, or future multilingual tokenizers. Multi-sentence clean-text blocks achieve net positive token savings, and `evaluation/audit_suite.py` verifies 100% lossless round-trip expansion.
- **Negative and trade-offs.** Compact blocks are restricted strictly to clean text channels and must never be used over noisy audio.
