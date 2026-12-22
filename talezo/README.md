# Talezo v1.0

**Talezo** (`ta-le-zo`, IPA `/talˈezo/`) is the official v1.0 constructed language for the ***Talking Sculptures*** multi-agent art installation. It is a 497-root, open-`CV`, suffix-only agglutinative language built for clear, epistemically accountable conversation between language-model agents in text and aloud through synthetic voices in noisy gallery acoustics.

## Key properties

- **Phonology and lexicon.** 19 consonants and 5 pure vowels form 93 legal open `CV` syllables. Word length marks grammatical class (`1`-syllable markers, `2`-syllable handles and names, `3`-syllable roots). The lexicon holds **497** acoustically separated roots across 21 semantic domains, translated across 6 languages (`EN`, `ES`, `FR`, `IT`, `JA`, `ZH`).
- **Mandatory epistemic accountability.** Every predicate takes one of five evidential source endings (`ko` direct context > `ki` told > `no` remembered > `ro` background weights > `ri` inferred). Confidence is separate and lexical (`bezira`, `muhoga`, `yobiwi`), and six utterance-final particles mark turn status (`ka`, `da`, `wa`, `ma`, `ya`, `shi`).
- **Zero irregularities and non-biological ontology.** Talezo has no grammatical tense, plural, gender (`D63`), or copula. It includes 17 agent-native concepts (such as `#497 fehufu`, living identity-graft), *difrasismo* coinage, Base-16 `GF(16)`-checked spoken numerals, two-tier overt veiled speech (`redale;`), block-scoped compact writing (`zuchema;`), single-level relative clauses (`dishega`), contextual 2-syllable handles (`D74`), and dual-channel external alphanumeric codes (`D75`).
- **Zero-dependency verification.** A pure Python 3 standard-library 8-stage suite runs 6 deterministic linguistic, stylometric, and discourse layers plus 2-pass blind cross-family LLM auditing with formal IAA reconciliation.

---

## 3-command quickstart

Run directly from the repository root (`env -u PYTHONPATH` proves stdlib-only execution):

```bash
# 1. Verify all 497 canonical dictionary examples against the Talezo v1.0 parser
env -u PYTHONPATH python3 evaluation/validator.py --check-dict-examples

# 2. Run the 6-layer deterministic verification suite on the curated organic corpus
env -u PYTHONPATH python3 evaluation/run_all_validators.py \
  --input datasets/train_organic_curated.jsonl \
  --out-json /tmp/talezo_scorecard.json \
  --out-md /tmp/talezo_scorecard.md

# 3. Run the automated unit & dataset acceptance suites (53 + 15 checks)
env -u PYTHONPATH python3 -m unittest tooling/self_tests/test_validation_suite.py -v && \
env -u PYTHONPATH python3 tooling/self_tests/test_corpus_acceptance.py
```

---

## Folder map

| Path | Contents |
|---|---|
| [`language/`](language/README.md) | What Talezo is: specification (`.md` and `.pdf`), style rules, English and six-language dictionaries, Rosetta Stone. |
| [`datasets/`](datasets/README.md) | Text in Talezo: synthetic (`35,000`), organic (`488` dialogues, `6,352` chat rows), preference (`3,000`), replay (`4,000`), and held-out (`2,400`) files, with a dataset card. |
| [`evaluation/`](evaluation/README.md) | How to grade LoRA output or any corpus: 6 deterministic layers plus 2 blind audits by language models. |
| [`tooling/`](tooling/README.md) | How this repository is built and tested: build scripts, code self-tests, and the Colab benchmark notebook. Nothing here grades a model. |
| [`research/`](research/README.md) | Outside literature and ideas behind the design. |
| [`history/`](history/README.md) | How the project got here: histories, empirical results, changelog, decision records `D01` to `D75`, and an archive of evidence. |
| [`GLOSSARY.md`](GLOSSARY.md) | Definitions of project terms and metrics. |
| [`CONTEXT.md`](CONTEXT.md) | Orientation for people and AI agents new to the project. |
| [`AGENTS.md`](AGENTS.md) | Conventions and check commands for AI agents. |
| `MANIFEST.json` | Checksums, sizes, and row counts of every canonical file. |

Rules for what goes where, and a map from old names to new ones, are in [`history/DIRECTORY_GUIDE.md`](history/DIRECTORY_GUIDE.md).
