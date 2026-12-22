# Research archive (`history/archive/`)

Evidence behind the decisions: detailed logs, result tables, figures, and the scripts that produced them. It was rescued from the working folders that came before this repository.

**These are historical records, not current rules.** Some describe words, rules, and file names that were later replaced. For the language as it stands, read [`../../language/`](../../language/README.md). For the conclusions, read [`../EMPIRICAL_RESULTS_LOG.md`](../EMPIRICAL_RESULTS_LOG.md).

## Contents

| Path | Contents |
|---|---|
| `detailed_decisions.md` | Full reasoning and evidence for `D01` to `D45`, as logged at the time. |
| `decision_register.md` | Short register of `D28` to `D75` with the reason for each. |
| `preregistration.md` | Rules fixed before the audio experiments ran. |
| `phonology_and_tts_findings.md` | What the Kokoro voice model accepts, and which sounds survived. |
| `phonotactics_report.md` | Full report of experiments `E0` to `E9`. |
| `blind_translation_test.md`, `blind_translation_test_answers.md` | The 40-item test of the Beta 1.1 specification and the reader's answers. |
| `reports/` | Audits of the acoustic benchmark (`T-D1`), the token benchmark (`T-D2`), and the two-pass blind audit (`T-C3d`). |
| `results/` | Result tables by experiment. Large trial tables are gzipped CSV. |
| `figures/` | Plots from the phoneme and syllable experiments. |
| `audio_lab/` | Scripts, settings, and word lists of the audio experiments and Pilot A evaluation. |
| `organic_collection/` | Prompts, quality rules, and output schema used to collect the organic dialogues. |

## Reading notes

- **`D45` has two meanings.** In `detailed_decisions.md` it is the Pilot A verdict. Everywhere else it is the rule for questions and answers, which is the official meaning.
- **Old paths.** Scripts, prompts, and some reports name folders that no longer exist. They are kept as written, and `../DIRECTORY_GUIDE.md` maps the main ones.
- **The scripts are for reference.** Unlike the rest of the repository they need third-party packages, pinned in `audio_lab/requirements.lock.txt`, and they will not run in place without path changes.
- **Sentence experiments.** `sentence_battery_eval.py` and `sentence_confirm_eval.py` expect a working folder holding `corpus_battery.jsonl`, `lexicon_500.csv`, `audio_channel.py`, `decoder.py`, `g2p_mapper.py`, and `rhythm_metrics.py` from `audio_lab/`, plus `lexicon_seed.csv` and `e1_confusion_costs.json` from `../../tooling/inputs/`.
- **Not kept.** Raw audio clips, the Pilot A model adapter and its training notebook, and superseded corpus versions.
