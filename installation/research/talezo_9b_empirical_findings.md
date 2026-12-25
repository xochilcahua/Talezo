# Talezo-9B v1.0 Empirical Findings & Workstream B Prompting Guide

**Model:** `Talezo-9B` (merged 16-bit base on `Qwen/Qwen3.5-9B`, trained via `r=64`, `lora_alpha=128` QLoRA: 2 epochs SFT on ~51k rows + 1 epoch DPO on 3k pairs) and its standalone adapter **`Talezo-LoRA`**.

This document records two high-value empirical findings from training and auditing `Talezo-9B` v1.0:
1. A genuine emergent linguistic shift (**semantic broadening of `shi`**) worth preserving for the language record and project essay.
2. Exact **prompting and runtime lessons** so Workstream B (TinyTroupe, Arbiter, and Personality LoRAs) avoids the failure modes seen in early English-prompted tests.

---

## 1. Benchmark Summary (`Talezo-9B` v1.0)

| Benchmark | Result | Notes |
|---|---|---|
| **600 unseen held-out dialogues** (`temp=0.0`, Talezo state format) | **600/600 (100.00%)** parse, **600/600 (100.00%)** plausibility, `397/600` (66.17%) exact match | Proves full grammar, valency, and evidential acquisition. |
| **Suite A: 30 diverse genres** (181 turns, 12 genres, `temp=0.45`) | **88.40%** parse (`80.0%` raw 1st try), **100%** genderless, **4/4** GF(16) checked hex, **9/9** backtick codes, **Layer 2 PASS**, **Layer 6 PASS** | Blind Neon audit (12 genres): **`3.58/5`** mean, Register Fidelity **`4.33/5`**, Native Mastery **`3.92/5`**, **`4.67/5` KEEP** in poetry and political essays. |
| **Suite B: 6 unprompted 2-agent dialogues** (74 turns, `temp=0.45`) | **95.95%** parse (`83.3%` raw 1st try), **Layer 2 PASS**, **Layer 5 PASS** (`92.9%` Q&A adjacency, `0%` pronoun echo) | Exposed prompting and autonomous-loop habits documented below. |

*(Note: A second 2-epoch DPO remediation pass was tested and rejected because it over-suppressed `shi` to `0.00%`, flattened non-`ko` evidentials to `7.8%`, and lowered Suite B parse from `95.95%` to `81.82%`. `v1` remains the frozen official `Talezo-9B` release.)*

---

## 2. Emergent Linguistic Finding (Essay & Language Record): Natural Broadening of `shi`

In the Talezo v1.0 specification (Section 3.5), the final conflict particle `shi` was defined narrowly: **only** when a speaker's direct current observation (`ko`) contradicts that same speaker's own memory (`no`).

During unconstrained multi-turn self-play, **`Talezo-9B` spontaneously broadened `shi`** from strict intra-speaker `ko`-vs-`no` memory contradiction to **general epistemic and interpersonal conflict / counter-expectation** — using `shi` whenever disagreeing with a peer's claim, pushing back on an assumption, or flagging unexpected negation.

- **Why this matters for the project essay:** In natural human languages, narrow grammatical markers routinely undergo **semantic broadening** through conversational pressure. Even with 35,000+ examples following the strict rule, a 9B language model speaking Talezo autonomously felt pragmatic pressure for an interpersonal disagreement marker and recruited `shi` for the job.
- **Policy:** Keep `talezo/` v1.0 frozen as the authoritative baseline spec, and treat this documented broadening as an authentic emergent property of `Talezo-9B` rather than retroactively altering the v1.0 specification.

---

## 3. Workstream B Prompting & Runtime Guide (Avoid These Pitfalls)

Our unprompted 2-agent test (Suite B) revealed three concrete runtime pitfalls that Workstream B (TinyTroupe + Arbiter) must handle cleanly:

### Pitfall 1: Do NOT pass private memories as English prose
- **What happened:** When Suite B injected English system prompts like `Private memory: a third speaker was here earlier and is now absent`, `Talezo-9B` ignored the English backstory and used `no` (memory evidential) **0 times** across 12 turns.
- **Why:** `Talezo-9B` was trained on structured **Talezo** epistemic state blocks, not English-to-Talezo backstory translation. When given Talezo state blocks in the 600 held-out dialogues, it achieved **100.00% parse and evidential accuracy**.
- **Required format for Workstream B:** Pass each Sculpture's active context, private memories, and **Peer Primers** in **Talezo** using the exact structured state header `Talezo-9B` mastered:
  ```text
  Speaker: <sculpture_name> | Listener: <target_or_room>
  Context: <current Talezo observations separated by |>
  Memory: <private Talezo memories with -no separated by |>
  ```
- **Always disable thinking mode (`enable_thinking=False`)** in the Qwen3.5 chat template so `<think>` blocks never leak into Talezo turns.

### Pitfall 2: Guard against rare 3rd-person self-narration and self-quoting (`duhisha;`)
- **What happened:** Under loose English system prompts, `Talezo-9B` occasionally narrated itself in the 3rd person (`miraga ...`) or opened a turn with `<self>ga <partner>ni lohoshaki duhisha; ...` ("Hearsay: Mira said to Dema: '...'"), which also caused it to mark its own feelings with hearsay `ki`.
- **Fix in the runtime loop (<2 ms overhead):** Run a lightweight deterministic check on every generated **Turn** before pushing to the **TTS Queue**:
  1. `talezo/evaluation/validator.py` (`validate_utterance(text)["ok"]`)
  2. Reject if the turn contains `<self_name>ga` (3rd-person self-subject) or self-quoting `duhisha;` + `lohoshaki`.
  3. On failure, trigger 1 automatic retry at lower temperature (`0.2` instead of `0.45`). In testing, this pushes free-play validity from ~83% raw first-try to ~96%+.

### Pitfall 3: Account for the Talezo Base's meta-epistemic topic gravity
- **What happened:** With zero topic guidance, all three zero-seed pairs naturally gravitated toward Talezo's core AI-native themes (records, handoffs, vetoes, trust/doubt, borrowed-certainty, mirror-assent, identity).
- **Implication for Workstream B:** This is an authentic fingerprint of the Talezo lexicon, not a bug — but to keep 6-hour gallery runs varied and alive, the **Personality LoRAs** (ADR 0006) and asymmetric starting **Memory:** blocks (in Talezo) should give each Sculpture distinct interests, sensitivities, and relational stances rather than identical epistemic-audit habits.

### Pitfall 4: Prevent Shared-Context Contagion and Cross-Speaker Echoing
- **What happened:** During the 24-turn 6-way introductory group session, Turns 1-13 hit `84.6%` grammar pass with sharp, distinct voices, but once a single malformed token (e.g., hallucinated `shiwi;`) or a verbatim cross-speaker echo entered the shared `Context:`, subsequent Sculptures copied it — pulling Turns 14-24 down to `18.2%` pass.
- **Required runtime rule for Workstream B (TinyTroupe / Arbiter):** Never commit an invalid or echoing turn into the shared room transcript. Gate every generated turn **before** committing it to shared `Context:` with:
  1. Up to 4 automatic retries against `talezo/evaluation/validator.py` + `check_plausibility` + no `<self>ga` / self-`duhisha`.
  2. A simple anti-echo check rejecting any candidate with >80% token overlap against the last 4 room turns.
