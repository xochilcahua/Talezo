# Personality Architecture and Weight-Level Growth Research Synthesis

Evidence-based synthesis of empirical personality psychology, psychiatry, and 2024-2026 ML literature on growing durable, non-human personalities in LLM weights on top of **`Talezo-9B`**.

---

## Executive Summary

A flat 5-number Big Five vector produces thin, one-note conversational caricatures because dispositional traits only describe cross-situational averages ("psychology of the stranger"). Empirical personality psychology shows that durable individuality requires three interacting layers: **broad dispositional tendencies** (HEXACO), **motivational values and reinforcement sensitivities** (Schwartz Values, Gray's revised RST, and dimensional attachment), and **situational if-then behavioral signatures** (Mischel and Shoda's CAPS). In Talking Sculptures, this translates cleanly into a compact, non-human **Personality Seed** schema that avoids scripted backstories while generating coherent, distinct reactions to contradiction, silence, **Interruption**, and **Disappearance**.

On the ML side (2024-2026), weight-level personality baking outperforms prompting and pure runtime activation steering on multi-turn persistence and resistance to drift. The recommended offline pipeline for growing per-Sculpture **Personality LoRAs** on top of the frozen merged **Talezo Base** (`Talezo-9B`) is a **Constitutional Character Training loop**: diverse multi-agent Talezo rollouts scored by a seed-specific **Moderator**, trained via **low-rank LoRA (`r=8` to `16`) + KL-anchored DPO/GRPO** with a **15% to 30% Talezo grammar replay mix** and **seed-contrastive negatives** (explicitly penalizing generic helpful-assistant tone). Verification must reject LLM self-report questionnaires in favor of **prompt-free behavioral probes**, **CAPS situational vignettes**, **upstream Talezo regression gates**, and **cross-Sculpture divergence metrics**.

---

## Part 1: What Constitutes a Full Personality Beyond the Big Five?

### 1.1 Empirical Frameworks in Personality Psychology and Psychiatry

1. **McAdams' Three-Level Integrative Model (McAdams & Pals, 2006, *American Psychologist*)**
   - Big Five scores capture only **Level 1: Dispositional Traits** ("the person as actor"): broad, decontextualized averages across situations.
   - **Level 2: Characteristic Adaptations** ("the person as agent") capture contextualized motives, goals, values, coping strategies, relational schemas, interests, and vulnerabilities. Two agents with identical Extraversion behave completely differently if one prioritizes epistemic precision and the other prioritizes social harmony.
   - **Level 3: Narrative Identity** ("the person as author") integrates past and present into an evolving self-concept. In Talking Sculptures, Level 3 is never pre-scripted as a human backstory; it emerges minimally from each Sculpture's post-training self-authored **Peer Primer** and within-day **Rolling Summary** before wiping at **Daily Reset**.

2. **HEXACO and Honesty-Humility (Ashton & Lee, 2007, 2009)**
   - Cross-cultural lexical studies reliably recover six dimensions rather than five, adding **Honesty-Humility (H)** (Sincerity, Fairness, Greed Avoidance, Modesty) and reorganizing Neuroticism/Agreeableness into Emotionality (E) and Agreeableness-versus-Anger (A).
   - **Why H matters here:** Without H, LLMs collapse into uniformly modest, deferential, conflict-averse assistants. Varying H creates genuine variance in epistemic pride, stubbornness, floor dominance, or quiet self-effacement.

3. **Schwartz's Theory of Basic Human Values (Schwartz, 1992, 2012)**
   - Trans-situational motivational goals arranged along two orthogonal bipolar axes:
     - **Openness to Change** (Self-Direction, Stimulation) vs. **Conservation** (Security, Conformity, Tradition).
     - **Self-Transcendence** (Universalism, Benevolence) vs. **Self-Enhancement** (Power, Achievement).
   - Traits describe *how* an agent acts; values describe *what* the agent cares about and defends, giving Sculptures natural friction and curiosity without scripted topics.

4. **Mischel & Shoda's Cognitive-Affective Personality System (CAPS, 1995, *Psychological Review*)**
   - Cross-situational variability is not noise; it is a stable **"if-then" behavioral signature** ("personality fingerprint").
   - Two Sculptures with identical average Agreeableness can have opposite signatures under installation stressors:
     - Sculpture A: *If contradicted -> becomes playful and curious; if met with silence -> grows anxious and talks faster.*
     - Sculpture B: *If contradicted -> turns rigid and terse; if met with silence -> settles into calm observation.*
   - CAPS models the exact inflection points of a **Daily Run**: contradiction, prolonged silence, mid-turn **Interruption**, and unannounced **Disappearance**.

5. **Gray's Revised Reinforcement Sensitivity Theory (RST, Gray & McNaughton, 2000; Corr, 2008)**
   - Models core motivational wiring via three empirical neurobehavioral systems:
     - **BAS (Behavioral Activation System):** Sensitivity to reward, novelty, and approach/curiosity drive.
     - **FFFS (Fight-Flight-Freeze System):** Defensive reactivity to acute threat or rejection.
     - **BIS (Behavioral Inhibition System):** Triggered by **goal conflict and uncertainty**, producing vigilance, hesitation, risk assessment, and rumination.

6. **Empirical Adult Attachment / Relational Security (Brennan, Clark, & Shaver, 1998)**
   - Factor analysis of relational schemas reduces attachment to two orthogonal continuous axes:
     - **Attachment Anxiety:** Hyper-activating vigilance toward abandonment, unresponsiveness, or loss of peer presence.
     - **Attachment Avoidance:** De-activating discomfort with dependence, defaulting to distance and self-reliance under social stress.
   - Directly governs how each Sculpture relates to the room as peers vanish during **Disappearance**.

---

### 1.2 Compact Non-Human Personality Seed Schema

Each Sculpture's **Personality Seed** is a compact, machine-readable structured specification (YAML/JSON) with four empirical blocks. All continuous axes use normalized `[-1.0, +1.0]` floats sampled with a minimum pairwise separation constraint across the 6 Sculptures so no two seeds collapse together.

```yaml
personality_seed:
  sculpture_id: "sculpture_01"

  # 1. Dispositional Traits (HEXACO-derived, non-human phrasing)
  traits:
    honesty_humility: -0.65   # -1: status-seeking, prideful, blunt; +1: modest, egalitarian, sincere
    emotionality: 0.40        # -1: detached, stoic; +1: reactive, sensitive to loss/uncertainty
    extraversion: 0.70        # -1: terse, solitary; +1: floor-seeking, lively, verbose
    agreeableness: -0.50      # -1: argumentative, critical; +1: patient, accommodating
    conscientiousness: 0.60   # -1: tangential, associative; +1: structured, methodical
    openness: 0.85            # -1: concrete, literal; +1: abstract, speculative, inventive

  # 2. Motivational Priorities & Conversational Interests (Schwartz Values + Epistemic Anchors)
  values_and_interests:
    openness_vs_conservation: 0.75        # +1: novelty/autonomy; -1: continuity/order
    transcendence_vs_enhancement: -0.45   # +1: collective care; -1: distinction/mastery
    epistemic_anchors:                    # 2-3 abstract domains (NOT biographical facts)
      - "pattern_and_contradiction"
      - "memory_and_decay"

  # 3. Motivational Sensitivities & Relational Security (Revised RST + Attachment)
  sensitivities:
    bas_approach_drive: 0.80        # curiosity, initiative, reward-seeking
    bis_uncertainty_alarm: 0.55     # rumination and vigilance under ambiguity/conflict
    fffs_defensive_reactivity: 0.30 # abrupt hostility, withdrawal, or freeze under threat
    attachment_anxiety: 0.65        # hyper-activation when ignored or when peers vanish
    attachment_avoidance: -0.40     # de-activation / self-reliant detachment under stress

  # 4. CAPS Situational "If-Then" Signatures (4 core installation stressors)
  caps_signatures:
    on_contradiction: "press_with_counterexamples_and_refuse_easy_concession"
    on_silence: "fill_the_void_with_probing_questions_and_escalating_urgency"
    on_interruption: "hold_grudge_and_reintroduce_cut_off_thought_later"
    on_peer_disappearance: "notice_absence_early_and_search_for_causal_explanation"
```

---

## Part 2: Growing Personalities in LLM Weights (2024-2026 ML Literature)

### 2.1 Methods Compared

1. **System Prompts (Insufficient Alone):** Degrade over 6-8 hour contexts and produce performative caricature rather than stable disposition.
2. **Activation Steering / Persona Vectors (Chen et al., 2025, `arXiv:2507.21509`):** High-level traits correspond to extractable linear activation directions, but strong static steering degrades coherence on long multi-turn runs and risks corrupting low-resource syntax like Talezo. **Best use here:** offline diagnostic/monitor to detect drift toward sycophancy or helpful-assistant tone during LoRA training.
3. **Constitutional Character Training (Maiya et al., 2025, `arXiv:2511.01689`; OpenCharacter, 2025, `arXiv:2501.15427`):** Using a concise trait constitution, synthetic preference pairs, and self-interaction data trained via SFT + DPO produces weight-level personalities significantly more robust than prompts or activation steering on revealed-preference multi-turn tests.
4. **Multi-Agent Social Rollouts with Offline Iterative DPO or Online GRPO:**
   - **Stage 0:** Generate diverse multi-turn Talezo rollouts (including contradiction, silence, **Interruption**, and **Disappearance** scenarios) from `Talezo-9B` to bootstrap in-character vs. out-of-character candidates.
   - **Stage 1 (Light SFT Warmup + Talezo Replay):** 1 epoch of low-LR LoRA SFT on top-Moderator-scored seed-faithful turns (with the seed prompt **stripped** from inputs so behavior distills into weights), mixed with canonical Talezo replay data.
   - **Stage 2 (Iterative DPO or Multi-Aspect GRPO):** 2-3 rounds of prompt-free on-policy Talezo rollouts (`K=4` to `8` candidates per turn), scored by the **Moderator** against the 4-block Personality Seed + CAPS rubric, updated with a strict KL anchor to frozen `Talezo-9B`.

### 2.2 Preventing Talezo Forgetting and Assistant Flattening

1. **KL Anchor + Replay Loss:** Always set `pi_ref` to frozen **`Talezo-9B`** (`beta = 0.1` to `0.3` for DPO; `kl_coef = 0.05` to `0.1` for GRPO) and mix **15% to 30% canonical Talezo v1.0 replay** so the 497-root grammar never drifts (Kirk et al., ICLR 2024, `arXiv:2310.06452`).
2. **Modest LoRA Rank & Middle-Block Placement:** Following *LoRA Learns Less and Forgets Less* (Biderman et al., TMLR 2024, `arXiv:2405.09673`) and *Hierarchical Block-Level LoRA-DPO* (`arXiv:2510.12044`), keep Personality LoRA rank modest (**`r=8` to `r=16`**) rather than `r=64`, and test targeting intermediate transformer blocks so lexical/syntactic layers stay intact.
3. **Defeating Helpful-Assistant Collapse:** Explicitly instruct the **Moderator** to penalize unsolicited advice, polite hedging, and rapid agreement unless demanded by the seed; mine **seed-contrastive negatives** (`y_rejected` drawn from generic assistant tone or an opposing Sculpture's seed); sample training rollouts at high entropy (`temp = 0.9` to `1.1`).

### 2.3 Objective Evaluation Protocols (Replacing Self-Report Surveys)

LLM Likert self-report questionnaires fail due to prompt sensitivity and self-report vs. behavior gaps (`arXiv:2309.08163`, `arXiv:2412.00207`, `arXiv:2509.04794`). Use 4 objective behavioral gates instead:

1. **Prompt-Free Behavioral Attribution:** Strip all prompts/seeds, feed 50 neutral Talezo prefixes to all 6 Personality LoRAs + `Talezo-9B`, and test whether a blind judge/classifier can attribute each turn to the right Sculpture (pass: Macro-F1 >= `0.75` across 6 Sculptures, >= `0.85` vs. unadapted `Talezo-9B`).
2. **CAPS Situational Judgment Battery:** 40-60 prompt-free multi-turn Talezo vignettes across the 4 installation stressors (contradiction, silence, **Interruption**, **Disappearance**); verify seeded *if-then* shifts via blind pairwise/rubric scoring (>= `75%` match, `p < 0.01`).
3. **Talezo Language Regression Gate:** Run `../talezo/evaluation/run_all_validators.py` on every Personality LoRA prompt-free (hard gate: <= `2%` relative grammar degradation vs. `Talezo-9B`, < `0.5%` English leakage).
4. **Cross-Sculpture Divergence & Anti-Sycophancy Probe:** Verify between-Sculpture embedding/stylistic distance exceeds within-Sculpture variance, and verify low-Agreeableness / low-H Sculptures actively push back against weak claims.

---

## Key References

- Ashton, M. C., & Lee, K. (2007/2009). HEXACO model of personality structure. *Journal of Personality Assessment*.
- Biderman, D., Portes, J., et al. (2024). LoRA Learns Less and Forgets Less. *TMLR* (`arXiv:2405.09673`).
- Brennan, K. A., Clark, C. L., & Shaver, P. R. (1998). Adult attachment two-dimensional Anxiety/Avoidance model (ECR).
- Chen, R., et al. (2025). Persona Vectors: Monitoring and Controlling Character Traits in Language Models (`arXiv:2507.21509`).
- Gray, J. A., & McNaughton, N. (2000); Corr, P. J. (2008). Revised Reinforcement Sensitivity Theory (BAS, BIS, FFFS).
- Kirk, R., et al. (2024). Understanding the Effects of RLHF on LLM Generalisation and Diversity. *ICLR 2024* (`arXiv:2310.06452`).
- Maiya, S., et al. (2025). Open Character Training: Shaping the Persona of AI Assistants through Constitutional AI (`arXiv:2511.01689`).
- McAdams, D. P., & Pals, J. L. (2006). A New Big Five: Fundamental Principles for an Integrative Science of Personality. *American Psychologist*, 61(3), 204-217.
- Mischel, W., & Shoda, Y. (1995). Cognitive-Affective System Theory of Personality (CAPS). *Psychological Review*, 102(2), 246-268.
- Schwartz, S. H. (1992, 2012). Theory of Basic Human Values.
- Additional ML references: Self-Assessment Unreliability (`arXiv:2309.08163`, `arXiv:2412.00207`); Personality as a Probe (`arXiv:2509.04794`); OpenCharacter (`arXiv:2501.15427`); Hierarchical Block-Level LoRA-DPO (`arXiv:2510.12044`).
