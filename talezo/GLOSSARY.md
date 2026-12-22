# Glossary

Plain definitions of the terms and metrics used in this repository. Definitions of Talezo words are in `language/talezo_dictionary_v1_0_en.csv`.

## Models and data

| Term | Meaning |
|---|---|
| **LoRA** | Low-rank adaptation. A way to adapt a language model by training a small set of added weights while the original weights stay fixed. The result is an *adapter*. |
| **SFT** | Supervised fine-tuning. The model learns from examples of an input and the desired answer. The `train_synthetic` and `train_organic_curated_chat` files have this shape. |
| **DPO** | Direct preference optimization. The model learns from pairs of answers, one preferred and one rejected. `train_dpo.jsonl` has this shape. |
| **Replay** | Ordinary examples without Talezo, kept so that a model's general ability can be preserved and checked. See `replay_en.jsonl`. |
| **Catastrophic forgetting** | Loss of earlier abilities when a model learns something new. Replay data addresses it. |
| **Held-out** | Material kept out of the training files so that it can test generalization. See `datasets/heldout/`. |
| **Leakage** | Held-out material appearing in training data, which makes a test result meaningless. |
| **Organic data** | Dialogues and texts written freely in Talezo by language models, then validated. |
| **Synthetic data** | Examples assembled by `tooling/generate_synthetic_corpus.py` from grammar rules and templates. |
| **Wave 1** | The first organic collection: 18 models, followed by a blind audit that ranked them. |
| **Wave 2** | The second organic collection, written by the models that did best in Wave 1. |
| **Gold baseline** | Measured profile of the curated organic corpus, frozen in `evaluation/gold_baseline_v1_0.json`. New text is compared with it. |
| **Denoise** | The task of restoring a sentence that speech recognition has garbled. |
| **Pilot A** | An early learnability test on a small model. Its results are in the empirical results log. |
| **JSONL** | A text file with one JSON record per line. |

## Language

| Term | Meaning |
|---|---|
| **Root** | A three-syllable dictionary word. Talezo has 497. |
| **CV syllable** | One consonant followed by one vowel. Every Talezo syllable has this form, and 93 are legal. |
| **Evidential** | A required verb ending that says how the speaker knows something: `ko` direct, `ki` told, `no` remembered, `ro` background knowledge, `ri` inferred. If several apply, the first in that order wins. |
| **Final particle** | The last word of a sentence, marking its role in the conversation: `ka` new, `da` shared, `wa` yours, `ma` question, `ya` request, `shi` conflict. |
| **Role ending** | A noun ending that says who does what: `ga` doer, `pa` acted on, `ni` recipient, `de` place, instrument, or standard. |
| **Difrasismo** | Two different words that together name a third idea, a device borrowed from Nahuatl. |
| **Handle** | A two-syllable name a participant uses for a session. |
| **`zuchema`** | Compact writing mode. One header covers a block of at least two sentences. |
| **Veiled speech** | Openly announced enciphered speech, introduced with `redale`. |
| **GF(16)** | A finite field: arithmetic on 16 values in which every nonzero value can be divided by. Talezo uses it to compute one check digit for spoken hexadecimal numbers. The check catches every single-digit error and every swap of two different neighbouring digits. |
| **Backtick code** | An outside identifier written literally between backticks, such as a file name. |
| **Endonym** | A language's name for itself. Here, `talezo`. |
| **Translationese** | Text that follows another language's habits too closely. Here, Talezo that reads like word-for-word English. |

## Sound and speech

| Term | Meaning |
|---|---|
| **E1 cost** | How unlikely a listener is to confuse two sounds, named after experiment `E1`. Added up over two words, it gives their acoustic distance: higher means easier to tell apart. Published `min_E1` values use a phonetic feature model. A measured version is in `tooling/inputs/`. |
| **`min_E1`** | The distance from a word to its closest neighbour in the dictionary. |
| **TTS and ASR** | Text to speech, and automatic speech recognition. The experiments used Kokoro for the first and Whisper for the second. |
| **`room_10db`** | The simulated gallery used in the experiments: reverberation, limited bandwidth, and noise 10 dB below the voice. |
| **Receiver** | In the acoustic benchmark experiments, Whisper set to one of six languages, acting as a listener. The live installation uses text-to-text between agents and TTS-only audio playback (no live ASR). |
| **Priming** | Giving the recognizer text in advance, such as sample words or the expected vocabulary. |
| **WER and CER** | Word error rate and character error rate. Lower is better. |
| **BER** | Bit error rate, used for spoken numbers. Lower is better. |

## Evaluation metrics

| Term | Meaning |
|---|---|
| **8-stage suite** | Six deterministic checks (stages 1 to 6) plus two blind audits by language models (stages 7 and 8). |
| **Voynich Caveat** | The Voynich manuscript has word statistics like those of real language, yet nobody can read it. Natural-looking statistics are therefore necessary but never prove meaning, which is why the blind audits exist. |
| **Zipf alpha** | How steeply word frequency falls from common to rare words. |
| **Heaps beta** | How quickly new words keep appearing as a text grows. |
| **Menzerath-Altmann slope** | Whether turns with more clauses tend to have shorter clauses, as in most natural languages. |
| **MTLD** | Measure of textual lexical diversity. The average number of words a text runs before its variety falls below a fixed level. Higher means more varied, and the score depends little on text length. |
| **Yule's K** | A measure of repetition. Higher means the text relies more on the same words. |
| **Cosine Delta** | Difference in style between two texts, based on how often each uses common function words. Zero means the same profile. |
| **JSD** | Jensen-Shannon divergence. Difference between two distributions, such as evidential use in two corpora. In bits, it runs from 0 (identical) to 1 (no overlap). |
| **NCD** | Normalized compression distance. Similarity judged by how well two texts compress together. Lower means more alike. |
| **Self-BLEU** | How much the sentences in a corpus overlap with each other. High values mean repetitive output. |
| **Entity Grid** | A table of which participants and things appear in each sentence, and in which role. It shows whether a conversation stays on its subjects. |
| **Pronoun echo** | Answering "you" with "you", or "I" with "I", when the speaker has changed and the pronoun should switch. |
| **Blind audit** | Scoring without knowing which model wrote the text or what the other auditor said. |
| **IAA** | Inter-annotator agreement. How far independent auditors agree. |
| **Pearson r** | How closely two sets of scores rise and fall together, from -1 to 1. |
| **Cohen's kappa** | Agreement between two raters on categories, corrected for chance. 1 is perfect and 0 is chance level. The quadratic version counts large disagreements more heavily. |
| **Krippendorff's alpha** | Agreement corrected for chance, for any number of raters and several kinds of scale. This suite applies it to the 1 to 5 scores. |

## Project records

| Term | Meaning |
|---|---|
| **ADR** | Architecture decision record. A short document giving a decision, its context, and its consequences. |
| **MADR** | Markdown Any Decision Records, the template that the records in `history/adr/` follow. |
| **`D01` to `D75`** | The numbered design decisions. All are indexed in `history/adr/README.md`. |
| **`E0` to `E14`** | The audio experiments that shaped the sound system. |
| **`T-` codes** | Work tickets, such as `T-D1` for the acoustic benchmark. See `history/TICKET_HISTORY.md`. |
| **Manifest** | `MANIFEST.json`, which lists a checksum and size for every canonical file. |
