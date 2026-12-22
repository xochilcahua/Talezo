# Talezo v1.0 Stage 8: independent blind audit (Pass 2) and reconciliation protocol

**Purpose:** Cross-family independent verification of `blind_sample.jsonl` followed by deterministic Inter-Annotator Agreement (IAA) scoring, disagreement reconciliation, unblinding, and the final `SHIP` / `ITERATE` / `REJECT` checkpoint gate.

---

## 1. Independent Auditor 2 requirements (strict cross-family blindness)

1. **Different model family required.** Pass 2 MUST be executed by a frontier model from an **independent model family** different from Pass 1 (for example, if Pass 1 was **Gemini Neon** (`model_family: "gemini"`), Pass 2 MUST be **Claude Opus 5.5** (`model_family: "claude"`) or vice versa). Same-family double-scoring is invalid because correlated stylistic priors inflate apparent agreement.
2. **Double-blind isolation.** Pass 2 Auditor receives ONLY:
   - The identical `blind_sample.jsonl`
   - `language/talezo_dictionary_v1_0_en.csv`
   - The identical 6-criterion rubric, anchors, and thresholds from `blind_audit_pass1_rubric.md`
   Pass 2 Auditor MUST NEVER see:
   - Pass 1 scores, verdicts, or `cot_analysis`
   - `blind_key.json` or any checkpoint or model identifiers
3. **Identical output schema (`pass_number: 2`).** Pass 2 writes a single UTF-8 JSON file (for example, `pass2_audit.json`) using the exact same JSON schema as Pass 1:
   - `auditor_id` (for example, `"claude_opus_5_5_pass2"`)
   - `model_family` (for example, `"claude"`)
   - `pass_number`: `2`
   - `evaluations`: array of objects with `sample_id`, `cot_analysis` (Chain-of-Thought written BEFORE scores), `scores` (all 6 canonical keys, integer `1..5`), `mean_score` (exact 2-decimal mean within `0.02`), `verdict` (`KEEP` / `REVISE` / `DROP`), and `failure_tags`.
4. **Identical hard verdict thresholds:**
   - **`KEEP`**: `mean_score >= 3.80` and `min(scores) >= 3`
   - **`REVISE`**: `2.50 <= mean_score < 3.80` (with `min(scores) >= 2`), or `mean_score >= 3.80` with `min(scores) == 2`
   - **`DROP`**: `mean_score < 2.50` or `min(scores) == 1`

---

## 2. Deterministic IAA scoring and unblinding (`score_blind_audits.py`)

Once both `pass1_audit.json` and `pass2_audit.json` are sealed, run the deterministic reconciler:

```bash
python3 evaluation/score_blind_audits.py \
  --pass1 audits/pass1_audit.json \
  --pass2 audits/pass2_audit.json \
  --key audits/blind_key.json \
  --out-json audits/reconciled_report.json \
  --out-md audits/reconciled_report.md
```

### What `score_blind_audits.py` verifies automatically
1. **Schema and arithmetic integrity.** Confirms 1-to-1 `sample_id` bijection between Pass 1 and Pass 2, non-empty `cot_analysis`, all 6 criterion scores are integers in `[1, 5]`, `mean_score` matches the exact arithmetic mean within `0.02`, and `verdict` strictly matches the `KEEP`/`REVISE`/`DROP` thresholds. Any integrity error immediately forces `final_gate = "REJECT"`.
2. **Exact IAA metrics (zero third-party dependencies):**
   - **Pearson r** over paired sample `mean_score` vectors
   - **Cohen's kappa** over 3-way categorical verdicts (`KEEP`, `REVISE`, `DROP`)
   - **Weighted Quadratic kappa (QWK)** over all pooled `1..5` integer criterion ratings (6 per sample)
   - **Krippendorff's alpha** (interval metric) over all pooled `1..5` criterion ratings
   - **Exact verdict agreement %**
   - **Per-criterion QWK** across each of the 6 dimensions to pinpoint rubric drift
3. **Unblinding (`--key blind_key.json`).** Joins `sample_id` to `blind_key.json` ONLY AFTER scoring is complete, producing `unblinded_summary` tables grouped by `model_id` (checkpoint) and by `genre`.

---

## 3. Reconciliation procedure for contradictions and large disagreements

`score_blind_audits.py` extracts two mandatory review queues:

1. **Hard contradictions (`KEEP` vs `DROP`).** Any sample where one auditor rated `KEEP` and the other rated `DROP`.
   - Every `KEEP` vs `DROP` contradiction MUST be inspected manually (or adjudicated by a third independent tie-breaker model blinded to model identity).
   - Compare both `cot_analysis` blocks against the Talezo v1.0 dictionary and grammar spec to determine whether one auditor misread a root, missed an evidential or pronoun-echo error, or over-penalized a valid native construction.
   - Record the adjudicated verdict and root cause (rubric ambiguity, auditor error, or borderline sample) before re-running the release gate.
2. **Large mean disagreements (`|pass1_mean - pass2_mean| >= 1.0`).** Any sample whose Pass 1 and Pass 2 mean scores diverge by `1.0` point or more.
   - Review which specific criterion(s) diverged by `>= 2` points using the per-criterion summary.
   - If `> 5%` of samples show `|diff| >= 1.0`, audit the prompt and rubric calibration before trusting the batch verdict. Do NOT average away systematic disagreements.

---

## 4. Final release gate thresholds (`SHIP` / `ITERATE` / `REJECT`)

`score_blind_audits.py` emits a deterministic `final_gate` according to the following rules:

| Gate | Exact conditions | Required action |
|---|---|---|
| **`SHIP`** | **0** integrity errors, **0** `KEEP` vs `DROP` contradictions, `<= 5%` large disagreements (`\|diff\| >= 1.0`), `pearson_r >= 0.70`, `cohens_kappa >= 0.60`, `weighted_quadratic_kappa >= 0.65`, `krippendorff_alpha >= 0.65`, pooled `mean_score >= 3.80`, pooled `KEEP >= 75.0%`, pooled `DROP <= 5.0%` | Sample passes all 8 verification stages cleanly. |
| **`REJECT`** | Any integrity error (`> 0`), OR pooled `mean_score < 3.00`, OR pooled `DROP > 20.0%`, OR `krippendorff_alpha < 0.40`, OR `weighted_quadratic_kappa < 0.40`, OR `> 10%` `KEEP` vs `DROP` contradictions | Fails release gate. Inspect dominant `failure_tags`, integrity errors, and low-scoring criteria before accepting outputs. |
| **`ITERATE`** | Passes integrity checks and avoids `REJECT` triggers, but misses one or more `SHIP` thresholds (for example, `KEEP` in `55-74%`, moderate IAA `0.40-0.64`, or unresolved `\|diff\| >= 1.0` disagreements) | Partial pass. Adjudicate flagged disagreements and inspect per-genre and per-criterion weaknesses in `unblinded_summary`. |

Exit code of `score_blind_audits.py`:
- `0` on `SHIP` or `ITERATE`
- `1` on `REJECT`
