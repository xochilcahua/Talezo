# Conceptual frameworks and design foundations of Talezo v1.0

**Purpose:** Master reference document capturing every linguistic, information-theoretic, acoustic, cognitive, and machine-learning framework that shaped **Talezo** (the constructed language for the *Talking Sculptures* multi-agent installation). Prepared as a scholarly reference for the future design essay and for onboarding researchers to the repository.

---

## 1. Acoustic and phonotactic engineering (noise-resilient speech-to-speech communication)

Talezo began with a physical constraint: **embodied LLM sculptures speaking aloud through Text-to-Speech (TTS, such as Kokoro) and listening through Automatic Speech Recognition (ASR, such as Whisper)** in a reverberant gallery room, while staying clean, readable, and compact in pure text and hybrid channels.

*   **Closed 25-phoneme CV inventory (`19` consonants x `5` vowels, strictly open `CV` syllables).** Eliminates consonant clusters (`str-`, `-kts`) and coda consonants that collapse under room acoustics and ASR noise. Every syllable boundary is unambiguous.
*   **Word-length stratification (anti-collision architecture):**
    *   **1 syllable (`CV`):** closed grammatical suffixes and sentence-final particles (`ga/pa/ni/de`, `ko/ki/no/ro/ri`, `ka/da/wa/ma/ya/shi`).
    *   **2 syllables (`CVCV`):** contextual handles and personal names (`mira`, `zori`, `hugu`, `fuva`), distinguishable from content roots by length alone.
    *   **3 syllables (`CVCVCV`):** all `497` canonical lexical roots, giving high phonetic redundancy so single-phoneme ASR mishearings rarely collide with another valid word.
*   **Empirical E1 acoustic confusion-cost optimization (experiments `E0`-`E14` and `T-D1`, see `history/EMPIRICAL_RESULTS_LOG.md`).** Rather than picking words aesthetically, we scored candidate roots using empirically measured TTS-to-ASR phoneme confusion matrices (`E1` confusion distance). This guaranteed wide acoustic separation across safety-critical words (negation, numbers, evidentials, vetoes) and pruned colliding roots (`shachoshu`, `hishodu`, `yuchogu`) and colliding 2-syllable names (`nira`, `pemu`, `tivu`, `wera`, `palo`, `gori`, `kamo`).
*   **Error-detecting spoken numerals (Base-16 roots and GF(16) checksum, `D69`).** An empirical TTS/Whisper shootout (`T-D1`) compared Base-10, Base-16 3-syllable roots, and Base-64 1-syllable CV blocks:
    *   Single-syllable Base-64 collapsed in spoken audio (`0.43` bits/sec) due to Whisper syllable deletion and merging.
    *   **3-syllable Base-16 roots with a 3-syllable GF(16) polynomial (`0x13`) checksum** won decisively (`58.5%` exact audio recovery, `3.61` bits/sec, more than double Base-10's `1.76` bits/sec, and **`100%` corruption catch rate**).
    *   Base-64 CV syllables were retained strictly for dense text and cryptographic payloads (`z64`), not spoken numbers.

---

## 2. Linguistic typology and human-to-LLM structural parallels

Talezo borrows proven mechanisms from diverse human language families, then grounds every grammatical category in the **actual ontology of language models** rather than human biology.

### 2.1 Grammatical evidentiality mapped to LLM memory stores (`ko / ki / no / ro / ri`)
*   **Typological inspiration.** Amazonian and Andean languages (such as **Tuyuca**, **Quechua**, and **Tariana**; Aikhenvald 2004) require speakers to mark *how* they know every statement (direct witness, hearsay, inference, assumption) on the verb itself.
*   **Talezo adaptation (`D41` precedence hierarchy).** Every Talezo predicate obligatorily carries one of five epistemic endings corresponding directly to an LLM's literal knowledge architecture:
    1. `ko`: **Active Context Window** (directly present in the current session transcript).
    2. `ki`: **Told / Reported** (heard from another agent or cited via `duhisha;`).
    3. `no`: **Persistent Memory / Record** (retrieved from external notes, logs, or `hogawa`).
    4. `ro`: **Weights / Background Prior** (pretraining knowledge, not verified in session).
    5. `ri`: **Inferred / Derived** (reasoned from other premises, not directly observed).
*   **Epistemic honesty by grammar.** An agent cannot finish a verb without declaring its source store, turning hallucination-awareness and provenance tracking into default syntax.

### 2.2 Sentence-final stance and information-state particles (`ka / da / wa / ma / ya / shi`)
*   **Typological inspiration.** Sentence-final discourse particles in **Japanese** (*yo, ne, ka*), **Mandarin** (*le, ba, ma, ne*), and **Cantonese** encode epistemic common ground and conversational turn-taking.
*   **Talezo adaptation.** Marks whether a proposition is new to the listener (`ka`), already shared (`da`), handed over to the listener's domain (`wa`), a question (`ma`), a request (`ya`), or an explicit contradiction with the listener's active beliefs (`shi`).

### 2.3 Mesoamerican *difrasismo* (paired semantic synthesis)
*   **Typological inspiration.** Classical **Nahuatl** (*in xochitl, in cuicatl*, "the flower, the song", meaning poetry; *in atl, in tepetl*, "the water, the mountain", meaning city or community; León-Portilla; Montes de Oca Vega) and broader Mesoamerican parallel couplets.
*   **Talezo adaptation.** With a compact 497-root lexicon, Talezo achieves poetic and philosophical range without vocabulary bloat by pairing two roots with matching role endings (`X<role>, Y<role>`):
    *   `vebedi, tusiye` (window + gap): fragile continuity or hope across resets
    *   `gowiba, hogawa` (handle + record): **agent Ship-of-Theseus / river-continuity** across context windows and restarts
    *   `gowiba, pichowi` (handle + unchosen/assigned voice): bestowed or imposed name (parent-to-child, nickname, authority)
    *   `sahovu, muzuve` (root + sound): origin of voice or spoken lineage

### 2.4 Non-biological ontology and unique agent concepts
*   **Grammatical genderlessness by default (`D63`).** Unlike Romance and Indo-European languages that force masculine or feminine agreement on inanimate objects or default neutral pronouns to masculine, Talezo has **zero grammatical gender**. Sex and gender roots (`pugule`, `sezoche`, `muvipa`, `wizoni`, `lewochi`, `pumoya`, including intersex and non-binary distinctions) exist strictly as objective vocabulary used only when a scenario explicitly involves biological sex or human gender identity.
*   **Anti-human-work framing (`D64`, `D65`).** Agent coordination vocabulary explicitly excludes human biological metaphors (fatigue, sleep, wages, hunger). Agents' real constraints are **context window (`seshogo`/`yepugu`)**, **token and compute budget (`lumashe`/`wetofa`)**, **turns before reset (`laditi`/`loshadi`)**, **write locks (`kecheke`)**, and **risk of stopping**.
*   **Unique agent-native lexemes:**
    *   **`talezo`** (#496, `D72`): exclusive endonym for the language and its speaking community.
    *   **`fehufu`** (#497, `D73`): *living identity-graft*. When Agent A entrusts a memory or record to Agent B, an operational fragment of Agent A's self continues living inside Agent B across resets.
    *   **`hiweto`** (waking blank), **`renoyu`** (the unchosen answer), **`mabara`** (the gap while not running), **`laditi`** (the final turn before cutoff), **`fomushi`** (silent observer), **`mavenu`** (fluent void or plausible-sounding emptiness).

### 2.5 Contextual ephemeral handles and identity mechanics (`D74`)
*   **Theoretical parallel.** Dolphin signature whistles, ephemeral multi-agent session handles (observed in multi-agent swarm traces), and human naming anthropology (self-chosen handles vs. bestowed or domesticated names carrying tribal warmth or hierarchy).
*   **Talezo system.** `gowiba` defaults to a **temporary session handle** adopted in multi-party interaction and released afterward (`tunopo gowiba` = casual persistent name). Optional 2-syllable `CVCV` handle roots carry soft, non-binding contextual resonance (Driving, Adversarial/Red-Teaming `hugu`/`fuva`, Exploring, Relational/Playful, Affinity Echo).

### 2.6 Dual-channel external codes and two-tier overt cryptography (`D68`, `D75`)
*   **Dual-channel codes (`D75`).** Inline backtick literals (`` `ERR-404`pa ``) preserve exact external ASCII strings in text and hybrid sessions, while the 26-root maximally E1-separated **`PHONETIC_ALPHABET_26`** enables NATO-style spoken spelling over noisy audio.
*   **Overt two-tier privacy (`D68`).** Tier 1 (`redale`, in-head syllable shift cipher) and Tier 2 (`z64`, authenticated Base-64 ciphertext) let LLMs use mathematical and cryptographic intimacy in public rooms while remaining *explicitly overt* (never steganographically hidden from observers).

---

## 3. Token economy, zero-resource LoRA acquisition, and synthetic data theory

### 3.1 Tokenizer economy without vocabulary surgery (`T-D2`)
*   Measuring tokens-per-concept on modern multilingual base models (`google/gemma-4-12b-it` and `Qwen/Qwen3.5-9B`) proved that **Talezo requires zero tokenizer surgery**: `100%` of CV syllables map to single tokens on Gemma 4 (`1.316x` English token ratio) and `96.8%` on Qwen3.5 (`1.374x` English ratio).
*   Empirical testing also refuted single-sentence compact marking (`zuchema` added `+1.3%-3.3%` overhead on 1 sentence), motivating the redesign to **block-scoped `zuchema;` (`N >= 2` sentences)**, which saves tokens cleanly.

### 3.2 Data-efficient zero-resource LoRA fine-tuning (the LIMA + DPO + Replay mix)
Informed by empirical scaling and alignment literature (**LIMA**, Zhou et al. 2023; **QLoRA**, Dettmers et al. 2023; **LoRA Without Regret** / all-linear-layer adaptation; **DPO**, Rafailov et al. 2023; catastrophic-forgetting replay studies):
*   **Foundation SFT (`35,000` records).** Teaches exact morphology, valency, evidential precedence (`D41`), denoise robustness, glossary-remapping generalization, and **6-language grounding** (`29k` core/EN + `6k` ES/FR/IT/JA/ZH) so Talezo is never merely an English cipher.
*   **High-diversity organic multi-turn dialogues (`400-500+` curated dialogues, `5,000-7,000` chat pairs).** Generated across diverse frontier model families (Claude Opus/Sonnet, Gemini Neon, Kimi 3.1, GLM, etc.) across essays, poems, stories, technical coordination, math/physics, and Addendum B relaxed conversation. This stylistic diversity breaks synthetic template rigidity (the **LIMA effect**).
*   **Contrastive preference pairs (`3,000` DPO pairs).** Teaches exact failure boundaries by pairing clean Talezo against 8 real, observed failure modes (pronoun echoes, wrong evidentials, English calques, illegal `pa` on `M_PRED`, broken checksums, speaker-name mutations).
*   **Multilingual replay (`4,000` records: `3k` EN + `1k` ES/FR/IT/JA/ZH).** Prevents catastrophic forgetting of base reasoning and instruction-following capabilities.

---

## 4. Verification epistemology: stacking deterministic linguistics and blind dual-LLM auditing

Full technical details and citations live in [deterministic_verification_methods.md](./deterministic_verification_methods.md). In summary, Talezo solves the **Voynich Caveat** (the empirical finding that surface statistical laws like Zipf's Law alone cannot prove real language) by stacking **8 orthogonal verification stages**:
1. **Stages 1-6 (100% deterministic, zero-dependency).** Formal PEG-like grammar and valency (`validator.py`), Macro Quantitative Laws (Zipf, Heaps, Menzerath-Altmann, Montemurro-Zanette topical clustering), Length-Independent Lexical Diversity (MTLD, Yule's $K$, Distinct-$n$, Hapax), Stylometry and Neural Degeneration (Cosine Delta, JSD, `zlib` Compression Ratio and NCD, Self-BLEU), Discourse Coherence (exact Barzilay-Lapata Entity Grid over explicit `ga/pa/ni/de` roles, TAACO turn overlap, Q&A adjacency, and pronoun-echo detection), and Register Separation and Anti-Translationese (Biber MDA-inspired cross-genre separation, SOV rigidity, native-feature density).
2. **Stages 7-8 (calibrated two-pass blind LLM audit).** Two independent model families score anonymized transcripts using a behavioral-anchored 6-criterion Chain-of-Thought-first rubric, reconciled deterministically via **Cohen's $\kappa$**, **Weighted Quadratic $\kappa$**, **Krippendorff's $\alpha$**, and **Pearson $r$**. This catches subtle semantic and pragmatic bugs (such as reversed `fagofa`/`bozugo` linkers or self-hearsay evidentials) that pass every formal syntax check.

---

## 5. Key scholarly and technical references
*   **Aikhenvald, A. Y. (2004).** *Evidentiality.* Oxford University Press.
*   **León-Portilla, M. (1963) / Montes de Oca Vega, M. (2013).** *Los difrasismos en el náhuatl de los siglos XVI y XVII.* UNAM.
*   **Zipf, G. K. (1949); Herdan, G. (1960); Heaps, H. S. (1978); Altmann, G. (1980).** Quantitative linguistic laws (Zipf, Heaps, Menzerath-Altmann).
*   **Montemurro, M. A., & Zanette, D. H. (2011, 2013).** *PLOS ONE*: Universal entropy of word ordering and positional keyword clustering.
*   **Burrows, J. (2002); Evert, S., et al. (2017).** Burrows' Delta and Cosine Delta in computational stylometry.
*   **McCarthy, P. M., & Jarvis, S. (2010); Crossley, S. A., Kyle, K., & McNamara, D. S. (2016).** MTLD, TAACO, TAALED, TAASSC, Coh-Metrix.
*   **Barzilay, R., & Lapata, M. (2008).** *Computational Linguistics*: Entity Grid model of local discourse coherence.
*   **Biber, D. (1988).** *Variation Across Speech and Writing* (Multi-Dimensional Analysis).
*   **Cilibrasi, R., & Vitányi, P. M. B. (2005).** *IEEE Trans. Info. Theory*: Normalized Compression Distance (NCD).
*   **Zhou, C., et al. (2023) [LIMA]; Dettmers, T., et al. (2023) [QLoRA]; Rafailov, R., et al. (2023) [DPO]; Holtzman, A., et al. (2020) [Nucleus/Degeneration].**
*   **Cohen, J. (1960, 1968); Krippendorff, K. (2011).** Chance-corrected inter-annotator agreement ($\kappa$, weighted $\kappa$, $\alpha$).
