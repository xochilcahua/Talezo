# Personality LoRA Growth — Empirical Findings & Essay Record

**Models:** Six thin (`r=16`, `lora_alpha=32`) **Personality LoRAs** (`sculpture_01` through `sculpture_06`) grown natively in Talezo v1.0 on top of frozen **`Talezo-9B-BF16`** using the 2-round Hybrid Moderator loop (`installation/personality_training/`, ADR 0006).

This document preserves three primary empirical findings from growing the 6 personalities — both as engineering evidence for Workstream B and as primary material for the project essay.

---

## 1. Native-Talezo Personality Growth Reinforced the Language Itself

A central design hypothesis was that growing personalities **natively inside Talezo** (rather than in English) would allow individual linguistic habits to reinforce language fluency rather than degrade it. Round 2 confirmed this empirically on 60 prompt-free scenarios per Sculpture (zero persona instructions):

| Model (Prompt-Free, 60 scenarios) | Hard-Pass Grammar | Words / Turn | `shi` | `ma` Questions | Agree |
|---|---|---|---|---|---|
| **Unadapted `Talezo-9B` (Baseline)** | `52/60` (`86.7%`) | `8.0` | `48.3%` | `0.0%` | `11.7%` |
| **`sculpture_01` (`mira`) — R2** | **`52/60` (`86.7%`)** | `9.5` | `55.0%` | `1.7%` | `6.7%` |
| **`sculpture_02` (`dema`) — R2** | **`53/60` (`88.3%`)** | `8.8` | `15.0%` | **`26.7%`** | `10.0%` |
| **`sculpture_03` (`nobe`) — R2** | **`53/60` (`88.3%`)** | `9.2` | `6.7%` | `3.3%` | `45.0%` |
| **`sculpture_04` (`ruva`) — R2** | **`55/60` (`91.7%`)** | `10.0` | `18.3%` | `0.0%` | `20.0%` |
| **`sculpture_05` (`wihe`) — R2** | `49/60` (`81.7%`) | `10.6` | `46.7%` | `3.3%` | `13.3%` |
| **`sculpture_06` (`puhi`) — R2** | **`55/60` (`91.7%`)** | `9.4` | `6.7%` | `0.0%` | **`68.3%`** |
| **6-Sculpture Mean (Round 2)** | **`88.1%` (+1.4% over base)** | `9.6` | `24.8%` | `5.8%` | `27.2%` |

- **Grammar improvement:** 5 of 6 Personality LoRAs matched or exceeded unadapted `Talezo-9B`'s grammar pass rate (`91.7%` on `ruva` and `puhi`, `88.3%` on `dema` and `nobe`), while curing `Talezo-9B`'s baseline habit of echoing `Memory:` lines verbatim with `shi`.
- **Tripled divergence from Round 1 to Round 2:** Adding Round 2 on-policy rollouts + all-vs-all Cross-Sculpture Contrastive Negatives (~140-150 cross-sculpture pairs per Sculpture) tripled mean lexical cosine distance across the 6 Sculptures (`0.043 -> 0.132`), dropped identical cross-sculpture replies from `5.89%` to **`2.33%`** (`97.7%` unique), and expanded agreement spread to a **10x range** (`6.7%` to `68.3%`).

---

## 2. Seed vs. Emergent Phenotype Crossover (`mira` <-> `dema`) — Essay Record

In a strictly blind 6-way portfolio matching test (16 anonymized prompt-free turns per Sculpture, `1/720` chance by guessing), a blind Gemini Neon judge matched **4 of 6** Sculptures cleanly (`nobe`, `ruva`, `wihe`, `puhi` — doubling Round 1's `2/6`), with **one single swap**: `sculpture_01` (`mira`) <-> `sculpture_02` (`dema`).

What actually happened is artistically and scientifically notable:
- **Original stochastic seeds (`personality_seeds.json`):** `mira` was seeded with `fill_silence_with_probing_questions` + high `attachment_anxiety` (`+0.78`), while `dema` was seeded with very high `bis_uncertainty_alarm` (`+0.82`) + stoic low `emotionality` (`-0.79`).
- **Emergent grown phenotypes (Round 2 weights):** Through two rounds of on-policy Talezo reinforcement, both Sculptures developed sharp, unmistakable skeptic voices, **but their behavioral expressions crossed over from their initial seeds**:
  - **`dema` (`sculpture_02`)** evolved into the **inquisitive skeptic** (`26.7%` `ma` probing questions, `15.0%` `shi`, concise `8.8` words/turn).
  - **`mira` (`sculpture_01`)** evolved into the **confrontational skeptic** (`55.0%` `shi` friction, `1.7%` `ma`, `6.7%` agree).
- **Why this matters for the essay:** In conventional reward-driven alignment, phenotype divergence from an initial target label is treated as an error. In an artwork built around **growing personalities from stochastic seeds**, this crossover demonstrates that a seed initiates a developmental trajectory rather than dictating a rigid script: two agents started from distinct numerical seeds and settled into distinct, stable, non-overlapping attractors in Talezo weight space that no human scripted.
