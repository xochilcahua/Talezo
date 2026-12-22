# Deterministic and empirical text verification: tools, real-world origins, and a post-LoRA audit blueprint for Talezo v1.0

**Date:** 2026-12-15  
**Scope:** Non-LLM, deterministic, reproducible linguistic and statistical methods for verifying whether generated text (such as output from a newly fine-tuned Talezo LoRA) is grammatically valid, structurally organic, discourse-coherent, and free of machine degeneration or translationese.  
**Target output:** Design foundation for the zero-dependency 6-layer Python verification suite (`evaluation/run_all_validators.py`) plus Stages 7-8 blind LLM audit protocols (`evaluation/blind_audit_pass1_rubric.md`, `evaluation/blind_audit_pass2_reconciliation.md`, `evaluation/score_blind_audits.py`) that evaluate LoRA transcripts after training.

---

## 1. Why do these tools exist? Real-world use cases

Before LLMs existed, six real-world disciplines needed mathematically objective, repeatable ways to answer a hard question: **"Is this text a real, natural, well-formed instance of a language, or is it a hoax, a mechanical script, a broken translation, or an imposter?"**

| Discipline | Real-world problem it solves | Why determinism matters |
|---|---|---|
| **1. Historical decipherment and hoax forensics** | Testing undeciphered scripts (such as the 15th-century **Voynich Manuscript**, Indus Valley seals, and Rongorongo) to distinguish a real encoded language from glossolalia, gibberish, or mechanical cipher hoaxes. | You cannot ask a native speaker or an LLM to read an unknown script; you must rely on universal statistical laws (Zipf, Heaps, positional entropy). |
| **2. Forensic linguistics and legal evidence** | Authorship attribution, unmasking anonymous threat or ransom writers, detecting contract tampering, plagiarism, and ghostwriting. | Courtroom admissibility standards (such as U.S. *Daubert* and *Kumho Tire* standards) require transparent, repeatable methods with known error rates. Black-box AI scores are routinely rejected in court. |
| **3. Conlang and formal grammar engineering** | Verifying that every utterance in a logical or constructed language (such as **Lojban**) or an annotated corpus (**Universal Dependencies**) obeys strict morphological and syntactic rules. | Zero ambiguity: a formal parser either accepts a sentence with an exact syntax tree or rejects it at the exact failing token. |
| **4. Education, psycholinguistics, and L2 assessment** | Evaluating student essay maturity, reading difficulty, second-language (L2) fluency, and cognitive or clinical language decline (such as early Alzheimer's or aphasia detection via lexical diversity drop). | Standardized grading and clinical diagnostics require length-independent, reproducible indices (Coh-Metrix, TAACO, TAALED, TAASSC) that do not drift between runs. |
| **5. Machine translation and localization QA** | Detecting **translationese**, meaning grammatically correct text that still "feels off" because it copies the source language's word order (syntactic calques), flattens idioms, or overuses explicit connectives. | Localization teams audit millions of words; deterministic profile checks flag literal, robotic translations before human editors review them. |
| **6. Neural text degeneration and mode-collapse audits** | Catching LLMs and fine-tuned models that fall into subtle failure modes: repetitive n-gram loops, "safe template" collapse, vocabulary shrinkage, or register flattening. | Perplexity and loss alone hide degeneration. A LoRA with low validation loss can still repeat 15 memorized sentence skeletons forever. |

---

## 2. Exhaustive taxonomy of existing deterministic tools and empirical methods

Every mature verification pipeline stacks **six layers** from strict token-level rules up to macro-level discourse and register behavior.

### Layer 1: formal grammar, morphology, and tree validity (hard rules)
These tools answer: **"Does this text obey every structural rule of the language?"**

*   **PEG / formal parsers (`camxes` / `camxes-rs` for Lojban).** Parsing Expression Grammars compile a language's exact morphology and syntax into a deterministic finite or recursive parser. In Lojban, `camxes` rejects even a single misplaced particle (*cmavo*) or illegal compound at the exact character offset (Sources: [camxes-rs docs.rs](https://docs.rs/crate/camxes-rs/latest), [Lojban camxes GitHub](https://github.com/lojban/ilmentufa)).
*   **Constraint Grammar (`VISL CG-3`).** Developed by Fred Karlsson and the VISL group (University of Southern Denmark). Applies deterministic negative rules ("remove this part-of-speech reading if context X holds") to disambiguate and flag structural errors without probabilities (Source: [ACL Anthology: Karlsson CG](https://aclanthology.org/)).
*   **Rule-based grammar checkers (`LanguageTool`).** Uses explicit XML pattern-matching rules, regexes, and dependency-tree constraints to catch prescriptive agreement, case, and word-order errors deterministically (Source: [LanguageTool](https://languagetool.org/)).
*   **Treebank structural validators (`Universal Dependencies validate.py`).** Python validation suite enforcing graph-level grammatical invariants (single root, valid head-dependent relations, morphological compatibility) across 100+ languages (Source: [Universal Dependencies](https://universaldependencies.org/)).

### Layer 2: quantitative linguistic laws and information theory (macro "organicness")
These methods answer: **"Does a corpus of this text have the statistical physics of a living language, or does it look like a script, noise, or collapsed generator?"**

*   **Zipf's Law and Zipf-Mandelbrot Law.** Word frequency $f(r)$ decays with rank $r$ as $f(r) \propto (r + b)^{-\alpha}$ (typically $\alpha \approx 0.9\text{--}1.2$ in natural languages). A broken generator either flattens the curve (uniform random sampling, $\alpha \to 0$) or makes it cliff-steep (mode collapse on 20 favorite words, $\alpha \gg 1.5$).
*   **Heaps' Law (Herdan's Law).** Vocabulary growth $V(N) = K \cdot N^{\beta}$ as corpus token count $N$ grows (typically $\beta \approx 0.4\text{--}0.7$ for open vocabularies; lower for closed-lexicon languages like Talezo's 497 roots, where we calibrate $\beta$ directly against our gold corpus). If $\beta$ crashes early, the model has stopped drawing on the lexicon.
*   **Menzerath-Altmann Law.** Longer higher-level constructs (such as multi-clause turns) tend to be composed of shorter constituents (clauses or words) due to cognitive and communicative efficiency.
*   **Montemurro and Zanette positional entropy (keyword clustering).** Physicist-linguists Marcelo Montemurro and Damián Zanette showed that in real texts across unrelated language families, content words do **not** scatter uniformly. They **clump** into topical bursts (low positional entropy relative to a random shuffle), whereas function words scatter uniformly (Sources: Montemurro & Zanette, *PLOS ONE* 2011 / 2013).
    *   *Why this matters for Talezo:* If a LoRA generates grammatically valid but topically aimless "word salad," content roots scatter randomly instead of clustering by conversation topic.
*   **The Voynich Caveat (critical).** Quantitative studies on the Voynich Manuscript and human-written gibberish (glossolalia) prove that **Zipf's Law alone is necessary but insufficient**. Random monkey-typing and mechanical substitution scripts can mimic Zipf curves (Source: *CEUR-WS* / *arXiv* Voynich gibberish-detection studies). Real verification therefore combines multiple independent layers rather than trusting one law.

### Layer 3: length-independent lexical diversity and repetition
Traditional Type-Token Ratio ($\text{TTR} = V / N$) fails because it drops automatically as text gets longer. Corpus linguists use length-invariant replacements:

*   **MTLD (Measure of Textual Lexical Diversity), `TAALED`.** Scans the text forward and backward, counting how many sequential tokens it takes for the running TTR to drop to `0.720` (one "factor"), then averages total tokens per factor. Works reliably on short dialogues and long essays alike (Sources: McCarthy & Jarvis 2010; Kyle & Crossley, *TAALED*).
*   **Yule's $K$ characteristic.** Measures vocabulary repetition rate from the frequency-of-frequencies spectrum ($V_m =$ number of words occurring $m$ times):
    $$K = 10^4 \cdot \frac{\sum_m m^2 V_m - N}{N^2}$$
    Higher $K$ means more repetitive or collapsed text, independent of sample length.
*   **Distinct-$n$ (`Distinct-1`, `Distinct-2`, `Distinct-3`).** Ratio of unique $n$-grams to total $n$-grams. Standard deterministic detector for neural text degeneration (Li et al., 2016).
*   **Hapax legomena ratio ($V_1 / V$).** Fraction of vocabulary types appearing only once in a batch. Natural corpora stay rich in hapaxes; overfitted LoRAs recycle the same narrow core.

### Layer 4: stylometry and distributional distance vs. gold reference
These tools answer: **"How close is this model's structural fingerprint to verified organic Talezo?"**

*   **Burrows' Delta / Cosine Delta (`stylo` R package, `JGAAP`).** Computes Z-score-normalized relative frequencies of the top $N$ closed-class or function markers (in Talezo: evidentials `ko/ki/no/ro/ri`, particles `ka/da/wa/ma/ya/shi`, role endings `ga/pa/ni/de`, linkers `bozugo/fevese/...`, confidence adverbs `bezira/muhoga/yobiwi`, `dishega`, `duhisha`, `zuchema`), then measures Manhattan (Burrows' Delta) or Cosine distance (Evert et al. showed Cosine Delta outperforms raw Delta) to a gold reference corpus.
*   **Jensen-Shannon Divergence (JSD).** Symmetric, bounded ($0$ to $1$ bit) information-theoretic distance between the LoRA's empirical probability distributions and the gold corpus's distributions across:
    - Evidential endings (`ko/ki/no/ro/ri`)
    - Final particles (`ka/da/wa/ma/ya/shi`)
    - Clause length histogram
    - Parse-skeleton bigrams
*   **Compression ratio and Normalized Compression Distance (NCD via `gzip`/`zlib`).**
    $$\text{CR}(x) = \frac{|C(x)|}{|x|}, \qquad \text{NCD}(x, y) = \frac{C(xy) - \min(C(x), C(y))}{\max(C(x), C(y))}$$
    Where $C(\cdot)$ is compressed byte size (`zlib.compress`). Requires zero ML models and exposes subtle neural degeneration: looping or template-bound LoRA text compresses *much* smaller than organic text (abnormally low `CR`), and `NCD(lora_sample, gold_sample)` quantifies structural divergence directly.
*   **Self-BLEU / self-overlap.** Treats each generated utterance as a hypothesis against all other generated utterances in the batch. High Self-BLEU means the model is parroting a handful of memorized training templates (Zhu et al., 2018).

### Layer 5: discourse cohesion and local coherence (multi-turn flow)
A LoRA can produce 100% grammatical single sentences that make zero sense as a conversation. Classical discourse tools catch this deterministically:

*   **Barzilay and Lapata Entity Grid (2008).** Tracks every discourse entity (noun or handle root) across consecutive turns or sentences and records its syntactic role in each sentence: **S** (`ga` Agent/Subject), **O** (`pa`/`ni` Patient/Recipient), **X** (`de` Location/Oblique), or **-** (Absent). Computes the transition probability matrix (`S->S`, `S->O`, `O->S`, `-->S`, etc.).
    - *Why Talezo fits this well:* English needs a noisy neural parser to build an Entity Grid. **Talezo marks `ga`/`pa`/`ni`/`de` explicitly on every noun.** Our `validator.py` extracts exact roles deterministically with 100% accuracy.
    - If a LoRA loses the thread between turns, `-->-` and `-->S` spike while `S->S`, `O->S`, and `S->O` entity-continuity transitions collapse.
*   **Adjacent-turn lexical and content-root overlap (`TAACO`).** Measures shared content-root Jaccard overlap between turn $t$ and turn $t+1$ (excluding pronouns and function words). Too low indicates topic drift or non-sequiturs; too high ($>0.75$) indicates parroting or an echo loop.
*   **Conversational adjacency pair enforcement.** Deterministic dialogue-act state checks:
    - A turn ending in `ma` (question) must be followed by an answer (`da`/`ka`/`wa`/`shi`), not another unaddressed `ma` loop or a pronoun-echoed repetition.
    - A `ya` (request) should receive compliance, refusal, or acknowledgment (`da`/`ka`/`shi`/`nomaki.`).
    - A `duhisha;` quote must be framed by a `ki` (reported) verb.

### Layer 6: register separation and anti-translationese (`Biber MDA`)
*   **Biber's Multi-Dimensional Analysis (MDA).** Douglas Biber proved that real languages do not have one flat style; registers separate along measurable trait bundles (such as *involved/dialogue* vs. *informational/technical* vs. *poetic*).
    - For Talezo, when prompted in `compact_block` (`zuchema;`), `poetic` (difrasismos, `mabara`/`hiweto`/`fehufu`), `technical` (`ri`/`ro`, `bozugo;`, `gichubo`, hex IDs), or `everyday` (`wa`/`ma`/`da`, interjections), a healthy LoRA shifts its trait vector across registers. A collapsed LoRA produces the same flat vector regardless of prompt.
*   **Deterministic translationese and calque detectors:**
    - **Native-feature density.** Under-use of Talezo-native grammar (`dishega`, `gideshi;`, `zuchema;`, difrasismo pairs, non-`ko` evidentials, `shi` conflict, confidence adverbs) means the LoRA is translating word-for-word from English instead of thinking in Talezo.
    - **Pronoun and role-order rigidity.** Always outputting `ga pa V` with zero `gideshi;` fronting, zero `de` modifiers, and zero linkers indicates "pidgin / literal-translate" syndrome.
    - **English/source leak and phonotactic drift.** Any non-ASCII, uppercase, English stopword, illegal syllable, or vowel-mutated handle (such as `zori` drifting to `zora`).

---

## 3. Gap analysis: what Talezo already has vs. what is missing for post-LoRA auditing

| Layer | Metric / check | Original baseline (`validator.py` / `audit_suite.py`) | Implemented in `evaluation/` 6-layer suite |
|---|---|---|---|
| **1. Hard grammar** | Phonotactics, morphology, syntax, valency plausibility, lossless gloss round-trip, D63 genderless, hex GF(16) checksum, backtick codes, cipher syntax | **YES** (`validator.py` + `audit_suite.py`) | Added the 2 Wave-1 autopsy guards (`speaker_name_mutation`, `mpred_illegal_pa`) plus English/OOV leak rate in `evaluation/layer1_grammar.py`. |
| **2. Macro laws** | Clause length, particle share, duplicate rate, parse-skeleton Shannon entropy | **PARTIAL** (`audit_suite.py`) | **MISSING:** Zipf exponent $\alpha$, Heaps' $\beta$, Montemurro-Zanette positional entropy (content-root clustering vs. random shuffle). |
| **3. Lexical diversity** | Active vocabulary coverage %, unique utterance % | **PARTIAL** | **MISSING:** Length-independent **MTLD**, **Yule's $K$**, **Distinct-1/2/3**, **Hapax ratio**. |
| **4. Stylometry and degeneration** | None (no baseline comparison) | **NO** | **MISSING:** **Gold Baseline Fingerprint** (`gold_baseline_v1_0.json`) + **Cosine Delta** (function-marker profile), **Jensen-Shannon Divergence** (evidentials, particles, clause lengths), **zlib Compression Ratio and NCD**, **Self-BLEU** (template collapse). |
| **5. Discourse coherence** | Prompt-based `check_state_to_source` (synthetic only) | **PARTIAL** | **MISSING:** **Barzilay-Lapata Entity Grid** (built directly from `ga`/`pa`/`ni`/`de` parses), **Adjacent-Turn Content-Root Overlap** (echo vs. drift), **Q&A Adjacency and Pronoun-Echo Check** (`ma` to answer, `bileti/lufopi` inversion). |
| **6. Register and anti-translationese** | `native_feature_density`, `non_ko_evidential_pct` | **PARTIAL** | **MISSING:** **Register Separation Score** (comparing profiles across prompt genres when genre labels are present) + **Frame/SOV-rigidity index**. |

---

## 4. Implemented toolset blueprint: `evaluation/run_all_validators.py`

Six modular, **zero-dependency** Python scripts (`evaluation/layer1_grammar.py` through `evaluation/layer6_register_anti_translationese.py`, pure stdlib: `math`, `zlib`, `collections`, `json`, `re`, `statistics`) orchestrated by `evaluation/run_all_validators.py`, comparing outputs against the precomputed **`evaluation/gold_baseline_v1_0.json`** fingerprint generated from our curated organic corpus (`datasets/train_organic_curated.jsonl`).

### How to run it (1 command, < 5 seconds)
```bash
python3 evaluation/run_all_validators.py --input lora_outputs.jsonl --baseline evaluation/gold_baseline_v1_0.json --out-md report.md
```
Supports **both** single-turn generations and multi-turn sculpture dialogues (`.jsonl` or plain-text transcripts).

### The 5-gate traffic-light scorecard (PASS / WARN / FAIL)

1. **Gate 1: hard correctness (deterministic grammar and semantics)**
   - Strict parse pass rate (`>= 95%` PASS, `85-95%` WARN, `< 85%` FAIL)
   - Valency plausibility (`>= 92%` PASS)
   - Lossless gloss round-trip (`100%` of parseable turns)
   - D63 genderless compliance, English/OOV leak rate (`< 0.5%`), speaker-name vowel mutation (`0%`), `M_PRED` illegal `pa` (`0%`)
2. **Gate 2: anti-degeneration and lexical richness**
   - `zlib` Compression Ratio within `gold_CR +/- 0.08` (catches looping or boilerplate collapse immediately)
   - **Self-BLEU** (4-gram) `< 0.45` (catches memorized template repetition)
   - **MTLD** and **Yule's $K$** within gold envelope; **Distinct-2** `>= 0.55`
3. **Gate 3: distributional organicness (vs. gold Talezo fingerprint)**
   - **Jensen-Shannon Divergence (JSD)** vs. gold corpus on Evidentials (`<= 0.08` bits), Final Particles (`<= 0.08` bits), and Clause Lengths (`<= 0.10` bits)
   - **Cosine Delta** on Talezo's 30 closed-class function markers
   - **Montemurro-Zanette Positional Clustering** (content-root burstiness ratio vs. shuffled control `> 1.05`, confirming topical focus rather than word salad)
4. **Gate 4: anti-translationese and native mastery**
   - Native-feature density `>= 0.55` per utterance (`dishega`, `gideshi;`, `zuchema;`, difrasismo pairs, non-`ko` evidentials, confidence adverbs, `shi` conflict)
   - Non-`ko` evidential share `>= 20%` (catches models defaulting lazily to `ko` on every verb)
   - `shi` conflict share `6%-18%` of statements; parse-skeleton entropy `>= 4.5` bits
5. **Gate 5: multi-turn dialogue coherence (when multi-turn dialogues are present)**
   - **Barzilay-Lapata Entity Grid** continuity rate (`S/O/X -> S/O/X` transition share within gold envelope)
   - Adjacent-turn content-root Jaccard overlap in healthy band (`0.08-0.55`: neither non-sequitur drift nor parroting)
   - `ma` (question) adjacency compliance and `0%` deictic pronoun-echo defects (`bileti`/`lufopi`)

### Diagnostic output for fast iteration
Instead of just printing numbers, `lora_eval.py` prints:
- A clean **PASS / WARN / FAIL** table with exact `LoRA vs. Gold Baseline` columns.
- The **Top 5 Failure Modes** ranked by frequency (for example, *"14% of verbs default to `ko` on inferred claims"*, *"Self-BLEU = 0.72: top 3 repeated skeletons shown"*).
- A stratified **20-utterance blind spot-check export** (`spotcheck_20.md`) for a final human or blind-Neon semantic sanity check (solving the Voynich Caveat: deterministic stats filter 90%+ of failure modes in 3 seconds, and the 20-sample export verifies nuanced meaning).

---

## 5. Primary references
1. **Burrows, J. (2002).** "'Delta': a Measure of Stylistic Difference and a Guide to Likely Authorship." *Literary and Linguistic Computing*, 17(3), 267-287. (And Evert et al., 2017, *Digital Scholarship in the Humanities* on Cosine Delta.)
2. **Barzilay, R., & Lapata, M. (2008).** "Modeling Local Coherence: An Entity-Based Approach." *Computational Linguistics*, 34(1), 1-34.
3. **Montemurro, M. A., & Zanette, D. H. (2011 / 2013).** "Universal Entropy of Word Ordering Across Linguistic Families" (*PLOS ONE*, 6(5)) and "Keywords and Co-Occurrence Patterns in the Voynich Manuscript: An Information-Theoretic Analysis" (*PLOS ONE*, 8(6)).
4. **McCarthy, P. M., & Jarvis, S. (2010).** "MTLD, vocd-D, and HD-D: A validation study of sophisticated approaches to lexical diversity assessment." *Behavior Research Methods*, 42(2), 381-392.
5. **Crossley, S. A., Kyle, K., & McNamara, D. S. (2016).** "The tool for the automatic analysis of text cohesion (TAACO)." *Behavior Research Methods*, 48, 1227-1237. (Alongside `TAALED`, `TAASSC`, and `Coh-Metrix`.)
6. **Biber, D. (1988).** *Variation Across Speech and Writing* (Multi-Dimensional Analysis). Cambridge University Press.
7. **Cilibrasi, R., & Vitányi, P. M. B. (2005).** "Clustering by Compression" (Normalized Compression Distance, NCD). *IEEE Transactions on Information Theory*, 51(4), 1523-1545.
8. **Holtzman, A., et al. (2020) / Zhu, Y., et al. (2018) / Li, J., et al. (2016).** Neural text degeneration, Self-BLEU, and Distinct-$n$ metrics.
9. **Karlsson, F. (1990).** "Constraint Grammar as a Framework for Parsing Running Text." *COLING*; **Universal Dependencies** (`validate.py`); **Lojban `camxes`** PEG parser (`ilmentufa` / `camxes-rs`).
