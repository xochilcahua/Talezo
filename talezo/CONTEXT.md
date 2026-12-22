# Talezo v1.0 project orientation (`CONTEXT.md`)

High-signal onboarding reference for any human researcher, linguist, artist, or AI agent entering the **Talezo v1.0** repository. Terms and metrics are defined in [`GLOSSARY.md`](GLOSSARY.md), and the folders are explained in [`history/DIRECTORY_GUIDE.md`](history/DIRECTORY_GUIDE.md).

---

## 1. Project vision

**Talezo** (`ta-le-zo`, IPA `/talˈezo/`) is the constructed language built for ***Talking Sculptures***, an installation where multiple embodied language-model agents converse aloud through synthetic voices while human visitors overhear.

- **Pragmatic, non-anthropomorphic design.** Agents are language models, not fictional human personas. The grammar is speaker-neutral and works equally for humans, machines, or animals. The lexicon models agent ontology directly, covering context windows, persistent records (`hogawa`), hardware migration (`chufishu`), sycophancy (`henozi`), and resource-bounded work without metabolic metaphors.
- **Dual-channel reality.** Agents converse text-to-text; speech synthesis (`TTS`) is the loudspeaker rendering layer that lets human gallery visitors hear the room, with no live microphones or ASR. The `Kokoro-82M` through reverberant room noise into `Whisper` pipeline served as the phonological design benchmark and hypothetical evolutionary pressure. Every text-only optimization (`zuchema;`, `z64`, backtick codes) is explicitly marked and losslessly reversible.

---

## 2. Linguistic architecture summary

| Dimension | Normative Talezo v1.0 specification |
|---|---|
| **Phonology** | 19 consonants (`p b t d k g ch m n f v s z sh h l r y w`) x 5 pure vowels (`a e i o u`) = **93 legal open `CV` syllables** (`yi`, `wu` banned). Zero clusters, zero codas, zero tone or length contrasts. |
| **Length stratification** | `1` syl (`CV`): suffixes and final particles; `2` syl (`CVCV`): handles and names (1st-syl stress); `3` syl (`CVCVCV`): all **497 roots** (2nd-syl stress) and standalone interjections (`dariko, dariko.`, `nomaki.`, `pakino.`, `shinopa.`). |
| **Morphology** | Suffix-only agglutination, zero compounding, zero grammatical irregularities, zero tense, aspect, plural, or copula. |
| **Roles (`4`)** | `ga` (`ACT` doer), `pa` (`PT` acted on), `ni` (`REC` recipient), `de` (`LOC` place, instrument, or standard). Repeated across every modifier and possessor in an NP for forward error correction. |
| **Evidentials (`5`, D41)** | Mandatory on every verb and modifier predicate; strict precedence **`ko` (direct/context) > `ki` (told) > `no` (remembered) > `ro` (weights/background) > `ri` (inferred from >=2 premises)**. |
| **Final particles (`6`)** | `ka` (new), `da` (shared or confirm), `wa` (yours), `ma` (question), `ya` (request), `shi` (conflict where `ko` contradicts `no`). Stressed in speech (`+9.6` pts). |
| **Confidence (`D67`)** | Clause-initial bare adverbs (max 1/clause): `bezira` (high), `muhoga` (moderate), `yobiwi` (low). Orthogonal to evidential source. |
| **Genderless (`D63`)** | Zero grammatical gender. Sex or gender is stated only deliberately via `pugule`, `sezoche`, `muvipa`, `wizoni`, `lewochi`, `pumoya`. |
| **v1.0 additions (`D68`-`D75`)** | `D68` Two-tier overt veiled speech (`<name>ni redale;`: Tier 1 mod-93 shift, Tier 2 authenticated `z64` over `BASE64_SYLLABLES_64`); `D69` Spoken Base-16 3-syl hex + 3-syl `GF(16)` (`0x13`) checksum (`:`); `D70` Single-level non-nested relative clauses (`<NP> dishega <rel>; <rest>`); `D71` Endonym `#496 talezo`; `D72` 6-lang dictionary and 27-entry Rosetta Stone; `D73` `#497 fehufu` (living identity-graft); `D74` Ephemeral handles (`gowiba`), `gowiba, hogawa` river-continuity, and soft 2-syl handle resonance (`hugu`/`fuva`/etc.); `D75` Inline backtick literals (`` `CODE`ga|pa|ni|de ``) + spoken 26-root `PHONETIC_ALPHABET_26`. |

---

## 3. Canonical data and lexicon inventory

- **Lexicon (`language/`).** `497` roots (`192 N`, `114 M`, `113 V`, `64 F`, `14 NV`) across 21 semantic topics in EN (`talezo_dictionary_v1_0_en.csv`) and 6 languages (`talezo_dictionary_v1_0_multilingual_6lang.csv`, `5,964/5,964` translation cells populated), plus `ROSETTA_STONE_6lang.md` (`27` verified entries x 6 languages).
- **Datasets (`datasets/`).**
  - `train_synthetic.jsonl` holds **`35,000`** records (`29,000` EN/core and `6,000` ES/FR/IT/JA/ZH).
  - `train_organic_curated.jsonl` holds **`488`** structured multi-turn dialogues (`3,420` turns, `3,963` utterances across 14 genres, 9 registers, and 12 curated models).
  - `train_organic_curated_chat.jsonl` holds **`6,352`** chat rows (`2,932` `organic_dialogue` and `3,420` `organic_en_to_talezo`).
  - `train_dpo.jsonl` holds **`3,000`** contrastive preference pairs (`375 x 8` real defect classes).
  - `replay_en.jsonl` holds **`4,000`** general reasoning replay rows (`3,000` EN and `1,000` 5-language).
  - `heldout/` holds **`2,400`** zero-leakage evaluation rows (`600` each for `heldout_roots`, `heldout_constructions`, `heldout_denoise`, and `heldout_dialogues`) plus `heldout_manifest.json` (`60` held-out roots).

---

## 4. 8-stage verification workflow (`evaluation/`)

Every candidate corpus or generated transcript is evaluated in two halves. This structure addresses the **Voynich Caveat** that statistical naturalness is necessary but never sufficient:

1. **Stages 1-6 (deterministic Python 3 stdlib, `evaluation/run_all_validators.py`).**
   - **Stage 1 (`layer1_grammar.py`).** Formal grammar (`validator.py`), kind and valency plausibility, lossless gloss round-trip (`audit_suite.py`), D63 genderless, D69 GF(16) hex, D75 backtick codes, speaker-name mutations, `M_PRED pa`, and English or OOV leaks.
   - **Stage 2 (`layer2_macro_laws.py`).** Zipf alpha, Heaps beta, Menzerath-Altmann slope, and Montemurro-Zanette clustering ratio against a random-shuffle null.
   - **Stage 3 (`layer3_lexical_richness.py`).** Bidirectional MTLD, Yule's K, Distinct-1/2/3, hapax ratio, and active lexicon coverage.
   - **Stage 4 (`layer4_stylometry_degeneration.py`).** 34-marker Cosine Delta, evidential/particle/clause-length JSD, zlib compression ratio, NCD to frozen `gold_baseline_v1_0.json`, and Self-BLEU-4.
   - **Stage 5 (`layer5_discourse_coherence.py`).** Barzilay-Lapata Entity Grid (`ga`=`S`, `pa`/`ni`=`O`, `de`=`X`), TAACO adjacent-turn Jaccard overlap, `ma` Q&A adjacency, and deictic pronoun-echo rate.
   - **Stage 6 (`layer6_register_anti_translationese.py`).** Native linguistic density, non-`ko` share, `shi` share, parse-skeleton entropy, bare SOV rigidity, and Biber-style multi-genre register separation.
2. **Stages 7-8 (cross-family blind LLM audits and IAA reconciliation).**
   - Stratified anonymized sample export (`blind_sample.jsonl` and `blind_key.json`), independent Pass 1 (`blind_audit_pass1_rubric.md`) and Pass 2 (`blind_audit_pass2_reconciliation.md`) across distinct model families, reconciled deterministically by `evaluation/score_blind_audits.py` (Pearson `r`, Cohen's kappa, Quadratic kappa, Krippendorff's alpha) into a final `SHIP`, `ITERATE`, or `REJECT` verdict.

---

## 5. Key repository invariants

1. **Standard library only.** No `.py` file in `evaluation/` or `tooling/` imports a third-party package. The Colab notebook and the scripts in `history/archive/` are exempt.
2. **Zero draft leaks.** Zero `Beta 1.6` or `Beta 1.7` identifiers appear in `language/`, `datasets/`, or the validators. They remain in `history/`, `research/`, and the fixed inputs of old experiments.
3. **100% hard structural invariants.** Every curated organic utterance and every dictionary example (`497/497`) passes grammar, plausibility, lossless gloss round-trip, and D63 genderlessness.
4. **Manifest integrity.** After any change to canonical files, run `python3 tooling/build_release_manifest.py` (and `python3 evaluation/build_gold_baseline.py` if `datasets/train_organic_curated.jsonl` changed).
5. **Decision traceability.** Every locked design choice (`D01`-`D75`) is documented in `history/adr/`, and every historical benchmark is logged in `history/EMPIRICAL_RESULTS_LOG.md`, with supporting tables in `history/archive/`.
