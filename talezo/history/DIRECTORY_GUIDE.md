# Directory guide (`history/DIRECTORY_GUIDE.md`)

What each folder holds, what does not belong there, and where new files go. The last section maps old names to new ones.

## Principles

1. **One folder, one purpose.** Six top-level folders with plain names and no numeric prefixes.
2. **Grading and building are separate.** `evaluation/` grades models and corpora. `tooling/` builds and tests this repository.
3. **Current and historical are separate.** Only `history/archive/` may hold superseded material.
4. **Self-contained.** Code in `evaluation/` and `tooling/` uses the Python 3 standard library only. The exceptions are the Colab notebook and the archived scripts, which need third-party packages.
5. **No clutter.** No caches, operating-system files, raw audio, or temporary reports. The only zip is the fixed input pack of the Colab notebook.

## Root (`talezo/`)

| File | Purpose |
|---|---|
| `README.md` | Overview, quickstart, and folder map. |
| `CONTEXT.md` | Orientation for people and AI agents new to the project. |
| `AGENTS.md` | Conventions and check commands for AI agents. |
| `GLOSSARY.md` | Definitions of project terms and metrics. |
| `MANIFEST.json` | Generated checksums, sizes, and row counts. Do not edit by hand. |
| `.gitignore` | Excludes caches and operating-system files. |

**Does not belong:** drafts, logs, reports, or instructions on how to train a model.

## `language/`: what Talezo is

- **Holds:** the specification (`.md` and `.pdf`), the style rules, both dictionaries, and the Rosetta Stone.
- **Does not belong:** draft specifications, candidate word lists, scripts, or datasets.
- **New files:** a revised specification replaces the current one. Export its PDF again, add a changelog entry, and write a decision record if a rule changed. Dictionary edits must pass `evaluation/validator.py --check-dict-examples`.

## `datasets/`: text in Talezo

- **Holds:** the synthetic, organic, preference, and replay files, and `heldout/` for the evaluation splits. `README.md` is the dataset card.
- **Does not belong:** raw or rejected model output, zip files, or trial splits.
- **New files:** add organic batches with `tooling/ingest_organic_batch.py`, which also updates the chat version, gold baseline, and manifest.

## `evaluation/`: how to grade Talezo output

- **Holds:** the 8-stage suite. Stages 1 to 6 are deterministic checks, and stages 7 and 8 are blind audits by language models. Use it on the output of a fine-tuned model or on any corpus.
- **Does not belong:** generators, self-tests, or saved reports.
- **New files:** a new check goes here with tests in `tooling/self_tests/`.

## `tooling/`: how this repository is built and tested

- **Holds:** build scripts, the Colab benchmark notebook, `self_tests/` for tests of the code and shipped files, and `inputs/` for source files the scripts read.
- **Does not belong:** anything that grades a model, test output, or one-off scripts.
- **New files:** scripts go at the top level, tests in `self_tests/`, and their fixed source files in `inputs/`.

## `research/`: outside ideas behind the design

- **Holds:** literature syntheses and conceptual background, with a reading guide in `README.md`.
- **Does not belong:** our own measurements, which go in `history/`.

## `history/`: how the project got here

- **Holds:** the project and ticket histories, the empirical results log, the changelog, and this guide.
- **`adr/`:** decision records `0001` to `0008`, and an index of decisions `D01` to `D75`. The next record is `0009-*.md`.
- **`archive/`:** detailed logs, result tables, figures, and scripts from earlier stages. Contents are historical and may contradict current rules.
- **New files:** results go in `EMPIRICAL_RESULTS_LOG.md`, with supporting tables in `archive/results/`. Releases go in `CHANGELOG.md`.

## Rename log

### Folders

| First name | Second name | Current folder |
|---|---|---|
| `01_spec/` | `spec/` | `language/` |
| `02_dictionary/` | `lexicon/` | `language/` |
| `03_data/` | `data/` | `datasets/` |
| `04_validators/` | `validators/` | `evaluation/` |
| | `scripts/` | `tooling/` |
| | `tests/` | `tooling/self_tests/` |
| | `notebooks/` | `tooling/` |
| | `docs/` | `history/` |
| `audition_lab/` | | `history/archive/audio_lab/` (scripts) and `history/archive/results/` (tables) |
| `research/` | | `research/` (unchanged) |

### Files

| Former path | Current path |
|---|---|
| `notebooks/td1_td2_unified_colab.ipynb` | `tooling/acoustic_and_tokenizer_benchmark_colab.ipynb` |
| `tests/acoustic/td1_precheck.py` | `tooling/self_tests/test_acoustic_separation.py` |
| `tests/test_talezo_v1_data_upgrade.py` | `tooling/self_tests/test_corpus_acceptance.py` |
| `tests/test_post_lora_validation_suite.py` | `tooling/self_tests/test_validation_suite.py` |
| `tests/test_validator_v1.py` | `tooling/self_tests/test_golden_vectors.py` (updated to v1.0) |
| `scripts/generate_talezo_v1_data_full.py` | `tooling/generate_synthetic_corpus.py` |
| `scripts/organic_intake_autopsy.py` | `tooling/audit_organic_intake.py` |
| `data/organic_raw/` | `tooling/inputs/organic_raw/` |
| `lexicon/lexicon_seed.csv` | `tooling/inputs/lexicon_seed.csv` |
| `validators/BLIND_LLM_AUDIT_PASS1.md` | `evaluation/blind_audit_pass1_rubric.md` |
| `validators/BLIND_LLM_AUDIT_PASS2_AND_RECONCILIATION.md` | `evaluation/blind_audit_pass2_reconciliation.md` |
| `research/Research_brief_agent_to_agent_interaction.pdf` | `research/agent_to_agent_interaction_brief.pdf` |
| `research/Research_brief_update_v2.md` | `research/multi_agent_interaction_update.md` |
| `research/Conceptual_Frameworks_and_Design_Foundations.md` | `research/conceptual_frameworks.md` |
| `research/Deterministic_Text_Verification_Research.md` | `research/deterministic_verification_methods.md` |
| `DECISIONS.md` | `history/archive/detailed_decisions.md` |
| `DECISIONS_ALL.md` | `history/archive/decision_register.md` |
| `docs/PREREG.md` | `history/archive/preregistration.md` |
| `docs/REPORT_PHONOTACTICS.md` | `history/archive/phonotactics_report.md` |
| `docs/HANDOFF_PHONOLOGY.md` | `history/archive/phonology_and_tts_findings.md` |
