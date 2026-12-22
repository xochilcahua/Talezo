# Tooling inputs (`tooling/inputs/`)

Source files that the scripts and the notebook read. None of them is a dataset to evaluate or a normative reference.

| File | Used by | Contents |
|---|---|---|
| `e1_confusion_costs.json` | `test_acoustic_separation.py --e1-costs` | Phoneme confusion costs measured with six Whisper receivers (experiment `E1`). |
| `lexicon_seed.csv` | `generate_synthetic_corpus.py`, `test_acoustic_separation.py` | The original root list. The generator takes unused reserved roots from it. |
| `organic_raw/` | `generate_synthetic_corpus.py`, `audit_organic_intake.py` | Unfiltered Wave 1 output from 18 models, one file per model. It contains errors by design: the generator and the intake audit learn defect types from it. |
| `td1_td2_inputs.zip` | The Colab notebook | Fixed input pack of the `T-D1` and `T-D2` benchmarks. It holds Beta 1.6 files on purpose, so the experiment can be repeated as run. |

Clean organic data is in `../../datasets/train_organic_curated.jsonl`.
