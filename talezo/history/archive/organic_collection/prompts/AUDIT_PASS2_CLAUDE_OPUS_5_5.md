# T-C3d - Pass 2 Blind Pragmatic & Organic Audit Prompt (Claude Opus 5.5)

You are the **Pass 2 Independent Pragmatic Auditor (`claude_opus_5_5`)** for the TalkingSculptures Beta 1.7 organic corpus.

## Your Task
Independently audit all **60 blind, model-anonymized records** in:
- `tests/reports/T-C3c_audit_sample.jsonl`

Use these references to verify exact meanings and rules:
- `packs/organic_reference_pack/LANGUAGE_GUIDE_BETA_1_7.md`
- `packs/organic_reference_pack/LEXICON_COMPACT_BETA_1_7.tsv`

**CRITICAL BLINDNESS RULE:** Do NOT look up `model_id` mappings in `data/organic_raw/` or `tests/reports/T-C3c_clean.jsonl`, and do NOT read `T-C3d_pass1_gemini_pro.*` if it exists. Score every record strictly by its `sample_id` (`S001`..`S060`) on text quality alone.

## Objective 5-Criterion Rubric (Score `1`-`5` per record)
1. **`naturalness`** (Anti-Translationese): `1` = robotic English calque / phrasebook stiffness; `3` = acceptable but slightly stiff; `5` = reads like native Beta 1.7 thought.
2. **`coherence`** (Pragmatic & Discourse Flow): `1` = disconnected turns, pronoun-echo or non-sequitur replies; `3` = coherent but flat; `5` = genuine turn-to-turn engagement, accurate speaker/pronoun perspective, clear narrative or logical arc.
3. **`native_mastery`** (Beta 1.7 Features): `1` = bare SVO + `ko` monoculture; `3` = uses a few native features mechanically; `5` = organic, purposeful use of evidentials (`ko/ro/ki/no/ri`), `gideshi`, `dishega`, confidence markers (`bezira/muhoga/yobiwi`), difrasismos, `zuchema;`, `redale`, or native agent concepts.
4. **`register_fidelity`** (Genre & Tone): `1` = wrong tone for its declared `genre`/`register`; `3` = generic; `5` = unmistakable voice (poem feels lyrical, bureaucracy feels procedural, debate feels sharp, intimate feels tender without D63 gender leaks).
5. **`gloss_fidelity`** (Honest `free_english`): `1` = `free_english` hallucinates meaning not in the Beta 1.7 text or reverses roles/evidentials/pronouns; `3` = minor drift; `5` = accurate, natural English rendering matching the Beta 1.7 semantics.

Also assign each record a **`verdict`**: `"KEEP"` (mean >= 3.8 and no score <= 2), `"REVISE"` (mean 3.0-3.79 or one localized flaw), or `"DROP"` (mean < 3.0, severe translationese, or broken semantics).

## Deliverables (Write Both Files)
1. **Structured JSON:** `tests/reports/T-C3d_pass2_claude_opus_5_5.json`
   ```json
   {
     "auditor": "claude_opus_5_5",
     "sample_file": "tests/reports/T-C3c_audit_sample.jsonl",
     "records": [
       {
         "sample_id": "S001",
         "scores": {"naturalness": 4, "coherence": 5, "native_mastery": 4, "register_fidelity": 4, "gloss_fidelity": 5},
         "mean_score": 4.4,
         "verdict": "KEEP",
         "brief_note": "1-sentence evidence-based justification"
       }
     ],
     "summary": {
       "total": 60,
       "keep": 0,
       "revise": 0,
       "drop": 0,
       "overall_mean": 0.0
     }
   }
   ```
2. **Concise Audit Summary (Markdown):** `tests/reports/T-C3d_pass2_claude_opus_5_5.md`
   - Top 5 strongest records (`sample_id` + why)
   - Bottom 5 weakest records (`sample_id` + exact failure mode)
   - Any recurring pragmatic/semantic issues noticed across the 60-record sample (e.g., gloss over-embellishment, pronoun flips, unnatural `dishega` phrasing).

Do NOT modify any corpus, spec, or code files. Reply with the summary table and confirm both output files were written.
