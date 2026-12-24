# Four-Block Empirical Personality Seed and Native-Talezo RL Growth Loop

Each **Sculpture** grows its own **Personality LoRA** offline on top of the frozen merged **`Talezo-9B`** base using a **4-block empirical Personality Seed** grounded in personality psychology (HEXACO 6 traits, Schwartz Values + abstract epistemic anchors, Gray's Revised RST + Attachment sensitivities, and Mischel & Shoda CAPS situational "if-then" signatures). All training rollouts happen **natively in Talezo** so how each **Sculpture** uses the language reinforces both its individuality and its Talezo fluency.

## Context

- A flat 5-number Big Five vector captures only broad cross-situational averages and produces thin, one-note personas.
- Real conversational individuality — especially under contradiction, silence, **Interruption**, and **Disappearance** — depends on motives, interests, sensitivities, relational security, and situational "if-then" patterns (see [`../../research/personality_architecture_research.md`](../../research/personality_architecture_research.md)).
- Growing personalities natively in Talezo lets each **Sculpture** develop its own linguistic habits (sentence length, evidential preferences, difrasismos, questioning vs. asserting) as part of its personality.

## Considered Options

- **Hand-written character sheets in the system prompt:** Rejected. Drifts over 6 to 8 hours and feels performative.
- **Pure 5-number Big Five seed:** Superseded. Too narrow to capture values, sensitivities, vulnerabilities, and situational reactions to absence.
- **4-block empirical Personality Seed + native-Talezo Constitutional Character Training (low-rank LoRA + KL-anchored DPO/GRPO):** Selected. Grounded in empirical psychology and 2024-2026 character-training literature, with zero human backstory scripting.

## Consequences

- **Seed schema (zero human biography):** Each **Personality Seed** specifies (1) 6 **HEXACO** trait axes (including Honesty-Humility so agents do not collapse into uniformly deferential assistants), (2) **Schwartz** value priorities + 2-3 abstract epistemic anchors, (3) **Revised RST + ECR Attachment** sensitivities (approach drive, uncertainty alarm, defensive reactivity, attachment anxiety/avoidance), and (4) **CAPS** "if-then" signatures for `on_contradiction`, `on_silence`, `on_interruption`, and `on_peer_disappearance`.
- **Protecting `Talezo-9B` fluency during growth:**
  - Keep **Personality LoRA** rank modest (**`r=8` to `r=16`**) — enough capacity to shape temperament and linguistic style without overwriting the 497-root lexicon.
  - Anchor the KL penalty strictly to frozen **`Talezo-9B`** and mix **15% to 30% canonical Talezo v1.0 replay** into training.
  - Strip the seed prompt from training inputs so personality moves permanently into the weights, and mine seed-contrastive negatives (penalizing generic helpful-assistant tone).
- **Objective verification (replacing unreliable LLM self-report surveys):** Every trained **Personality LoRA** must pass four prompt-free checks: (1) blind Sculpture attribution (Macro-F1 >= `0.75`), (2) 40-60 CAPS situational Talezo vignettes, (3) `../talezo/evaluation/run_all_validators.py` regression gate (<= `2%` grammar drop vs. `Talezo-9B`), and (4) cross-Sculpture divergence + anti-sycophancy probe.
- **Peer Primers** are authored by each **Sculpture** in Talezo only after its **Personality LoRA** passes all four checks.
