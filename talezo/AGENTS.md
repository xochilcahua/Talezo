# Agent conventions and verification commands (`AGENTS.md`)

Operational rules for coding and research agents working inside the **Talezo v1.0** repository (`talezo/`). Read `CONTEXT.md` and `history/DIRECTORY_GUIDE.md` before making structural edits. Use `GLOSSARY.md` for terms.

---

## Core invariants

1. **Pure Python 3 stdlib only.** Never introduce third-party dependencies into `evaluation/` or `tooling/`. The Colab notebook and `history/archive/` are exempt. Run all Python commands with `env -u PYTHONPATH` to prove zero external imports.
2. **Preserve canonical lexicon and data integrity.**
   - Do not modify `language/talezo_dictionary_v1_0_en.csv` or `language/talezo_dictionary_v1_0_multilingual_6lang.csv` without re-verifying `497/497` examples via `evaluation/validator.py --check-dict-examples`.
   - Do not weaken assertions in `tooling/self_tests/` or loosen thresholds in `evaluation/` to make failing data pass.
3. **Organic batch ingestion protocol.** To add new organic JSONL batches (such as Wave 2 completions), always use `tooling/ingest_organic_batch.py` (test first with `--dry-run`). It validates against Layer 1, deduplicates, appends to `datasets/train_organic_curated.jsonl`, regenerates `datasets/train_organic_curated_chat.jsonl`, rebuilds `evaluation/gold_baseline_v1_0.json`, and updates `MANIFEST.json`.
4. **Keep the repository clean.**
   - Do not commit `__pycache__/`, `.DS_Store`, temporary reports, or zip archives inside `talezo/`. The one permitted zip is `tooling/inputs/td1_td2_inputs.zip`. Direct scratch CLI outputs to `/tmp/`.
   - Put tools that grade models or corpora in `evaluation/`, and build scripts and self-tests in `tooling/`.
   - Treat `history/archive/` as read-only evidence. Do not cite it as a current rule.
   - Never reintroduce numeric folder prefixes (`01_spec/`, `02_dictionary/`, `03_data/`, `04_validators/`) or legacy `Beta 1.6` or `Beta 1.7` labels into normative assets.
   - If `language/Talezo_Specification_v1.0.md` changes, re-export `language/Talezo_Specification_v1.0.pdf` and log the update in `history/CHANGELOG.md` (and `history/adr/` for normative architectural changes).
5. **Rebuild `MANIFEST.json` last.** After any canonical file addition or edit, run `env -u PYTHONPATH python3 tooling/build_release_manifest.py` and verify with `--check`.

---

## Standard verification commands

Run all commands from the `talezo/` repository root:

```bash
# 1. Lexicon example integrity (497/497 PASS)
env -u PYTHONPATH python3 evaluation/validator.py --check-dict-examples

# 2. Full 8-stage verification unit & integration suite (53/53 PASS)
env -u PYTHONPATH python3 -m unittest tooling/self_tests/test_validation_suite.py -v

# 3. Dataset acceptance suite (15/15 PASS)
env -u PYTHONPATH python3 tooling/self_tests/test_corpus_acceptance.py

# 4. Validator golden vectors (exit 0)
env -u PYTHONPATH python3 tooling/self_tests/test_golden_vectors.py

# 5. Acoustic separation (exit 0)
env -u PYTHONPATH python3 tooling/self_tests/test_acoustic_separation.py

# 6. 6-layer deterministic scorecard on curated organic corpus (Exit 0, all 6 PASS)
env -u PYTHONPATH python3 evaluation/run_all_validators.py \
  --input datasets/train_organic_curated.jsonl \
  --out-json /tmp/talezo_repo_check.json \
  --out-md /tmp/talezo_repo_check.md

# 7. Rebuild and verify MANIFEST.json
env -u PYTHONPATH python3 tooling/build_release_manifest.py
env -u PYTHONPATH python3 tooling/build_release_manifest.py --check
```
