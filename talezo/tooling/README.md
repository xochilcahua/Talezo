# Tooling (`tooling/`)

Internal build scripts, code self-tests, and one Colab benchmark notebook. **Nothing here grades a model or a corpus.** To grade LoRA output or a corpus, use [`../evaluation/`](../evaluation/README.md).

## Build scripts

| File | What it does | Try it |
|---|---|---|
| `generate_synthetic_corpus.py` | Builds the synthetic, preference, replay, and held-out files in `datasets/`. | `python3 tooling/generate_synthetic_corpus.py --help` |
| `audit_organic_intake.py` | Checks raw model output, separates specification friction from model error, and exports blind samples. | `python3 tooling/audit_organic_intake.py --self-test` |
| `ingest_organic_batch.py` | Validates, deduplicates, and adds a new organic batch to `datasets/`, then rebuilds the gold baseline and manifest. `--dry-run` changes nothing. | `python3 tooling/ingest_organic_batch.py --input "batch/*.jsonl" --dry-run` |
| `build_release_manifest.py` | Writes `MANIFEST.json`, or verifies it with `--check`. | `python3 tooling/build_release_manifest.py --check` |

## Code self-tests (`self_tests/`)

| File | What it tests | Expected |
|---|---|---|
| `test_validation_suite.py` | The code in `evaluation/`: all 8 stages, standard-library-only imports, baseline reproducibility, and audit scoring. | 53 of 53 |
| `test_corpus_acceptance.py` | Counts, schemas, and content rules of the shipped dictionary and datasets. | 15 of 15 |
| `test_golden_vectors.py` | The validator against fixed valid and invalid sentences in 12 families, 50 specification examples, and all dictionary examples. | exit 0 |
| `test_acoustic_separation.py` | Acoustic distance between roots, names, and checksum codes. CPU only. | exit 0 |

```bash
env -u PYTHONPATH python3 -m unittest tooling/self_tests/test_validation_suite.py
env -u PYTHONPATH python3 tooling/self_tests/test_corpus_acceptance.py
env -u PYTHONPATH python3 tooling/self_tests/test_golden_vectors.py
env -u PYTHONPATH python3 tooling/self_tests/test_acoustic_separation.py
```

### Two sources of acoustic cost

By default, `test_acoustic_separation.py` uses a built-in phonetic feature model. The `min_E1` values in the dictionary and specification come from that model. To use the confusion matrix measured with six Whisper receivers instead, add `--e1-costs tooling/inputs/e1_confusion_costs.json`. The two give different numbers, so do not mix them in one comparison.

| Measure | Feature model (default) | Measured matrix |
|---|---:|---:|
| Smallest distance between two roots | 1.7500 | 1.5544 |
| Median nearest-neighbour distance | 2.7000 | 2.6446 |
| High-risk pairs (safety-critical) | 74 (49) | 85 (53) |

## Colab benchmark notebook

`acoustic_and_tokenizer_benchmark_colab.ipynb` needs a cloud GPU. It measures speech recovery of roots and names, compares spoken number systems, and counts tokens on two production tokenizers. It records the experiment as run on the Beta 1.6 lexicon, and its input pack is `inputs/td1_td2_inputs.zip`. Its automatic `base10` recommendation is an artefact: the code left three-syllable hex roots out of the candidate list. Results and the corrected reading are in section 4 of [`../history/EMPIRICAL_RESULTS_LOG.md`](../history/EMPIRICAL_RESULTS_LOG.md).

## Inputs

See [`inputs/README.md`](inputs/README.md).

## Rebuilding the synthetic data

The shipped files in `datasets/` are the canonical copies. The generator does not reproduce all of them byte for byte, because some choices follow Python's hash ordering, which varies between runs. In two test builds, `replay_en.jsonl`, `heldout_roots.jsonl`, `heldout_constructions.jsonl`, `heldout_denoise.jsonl`, and `heldout_manifest.json` matched exactly. About 3% of rows differed in `train_synthetic.jsonl`, about 1% in `train_dpo.jsonl`, and 13% to 15% in `heldout_dialogues.jsonl`. Write test builds to a separate folder.
