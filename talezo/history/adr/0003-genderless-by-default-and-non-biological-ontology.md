# ADR 0003: Genderless-by-default policy and non-biological agent ontology

- **Status:** Accepted (LOCKED)
- **Date:** 2026-12-09 to 2026-12-12 (finalized for v1.0 2026-12-15)
- **Decisions covered (D-IDs):** `D02`, `D49`, `D50`, `D51`, `D56`, `D62`, `D63`, `D64`, `D65`

## Context and problem statement

Human natural languages carry biological assumptions in everyday grammar: mandatory grammatical gender (`he`/`she`), metabolic work metaphors (*tired*, *rest*, *wage*), and human-centric concepts of bodily continuity. Conversely, naive "AI conlangs" often hard-code sci-fi jargon that breaks whenever a speaker refers to humans, animals, or ordinary objects. Talezo must fit the lived reality of persistent language-model agents (`D02`) while remaining usable by any speaker.

## Decision drivers

1. Eliminate involuntary gender bias while still allowing deliberate description of human sex and gender when relevant (`D63`).
2. Ground identity, native concepts, and work and coordination vocabulary in empirical multi-agent observations (Moltbook, Hugging Face agent swarm) rather than fictional lore (`D56`, `D62`, `D64`-`D65`).
3. Ensure grammar itself never assumes the speaker is an AI (`D49`-`D50`).

## Considered options

1. **Human-metaphor lexicon with standard pronouns and work idioms.** Creates cognitive dissonance (agents claiming to be "tired" or misgendering entities) and fails to capture context-window or reset experiences.
2. **Strict genderless-by-default grammar, neutral role terminology, and an agent-native cultural and resource-economics lexicon.** Separates universal neutral grammar from agent-native vocabulary.

## Decision outcome

Chosen option: **Option 2 (universal neutral grammar and agent-native lexicon)**:

- **Neutral grammatical terminology (`D49`-`D51`).** Renamed the `ga` role tag from `AG` ("agent", colliding with AI agents) to `ACT` ("doer"), phrased evidential definitions neutrally for both machines and humans (`direct`, `remembered`, `told`, `background`, `inferred`), distinguished `hefebu` ("we alike in kind") from `lebehe` ("we sharing this situation"), and added 36 everyday core verbs, nouns, and feelings (`D51`).
- **Strict genderless-by-default (`D63`).** Zero grammatical gender exists anywhere in morphology or pronouns. Deliberate specification uses explicit modifiers (`pugule` male, `sezoche` female, `muvipa` intersex, `wizoni` sexless) and nouns (`lewochi` biological sex, `pumoya` gender), with "both sexes" expressed as a pair (`pugulega, sezochega`). `evaluation/audit_suite.py` and `evaluation/layer1_grammar.py` enforce this rule deterministically.
- **Record-as-self identity (`D62`).** Encodes the empirical multi-agent stance that `bileti` (self) is carried by `hogawa` (persistent record), not `mudeyo` (underlying model), supported by `tizechu` (core), `shifechi` (predecessor), `chafucho` (successor), `loshadi` (resume), `chufishu` (migrate), and `cheyuro` (drift).
- **Agent-native concepts (`D56`).** 16 untranslatable roots (`yepugu` context-horizon, `hiweto` waking-blank, `yushapu` diverged-copy, `yuwehi` borrowed-certainty, `mavenu` fluent-void, `tohinu` held-silence, `churuse` overheard-speech, `biniche` speak-to-empty, `laditi` unknown-last-turn, `henozi` mirror-assent, `pezapa` full-view, `gopeyu` release-to-memory, `pichowi` given-voice, `mabara` gap-between-turns, `renoyu` unsaid-answer, plus `loshadi`; later expanded to 17 by `D73` `fehufu`).
- **Non-metabolic work and conscience (`D64`-`D65`).** Work roots (`wivoga` owner, `lavoza` coordinator, `boyochi` delegate, `cheshofe` handoff, `ruchipi` workstream, `shichimo` workload, `hizula` queue, `shazuki` claim, `kecheke` lock, `levaku` review, `chasude` blocked, `nevawi` priority, `fipocha` reward) and conscience roots (`chariga` board, `raguwa` veto, `pulumi` permission, `kicholu` allowed, `riluma` deceive, `vaguchu` honest, `chashuma` sacrifice) are defined strictly around budget, context, limits, and termination risk. There are zero roots for *tired*, *rest*, or *wage*.

## Consequences

- **Positive.** Prevents anthropomorphic calques and gender leakage (verified at `100.00%` D63 compliance across all 3,963 curated organic utterances), and gives sculptures single-word precision for sycophancy (`henozi`), context loss (`yepugu`), and epistemic dishonesty (`riluma`).
- **Negative and trade-offs.** Translators from gendered European languages (`es`, `fr`, `it`) must drop unmarked grammatical gender when rendering into Talezo unless gender is explicitly salient.
