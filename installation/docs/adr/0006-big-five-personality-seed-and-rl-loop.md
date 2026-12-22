# Big Five Personality Seed and Self-Reinforcement Loop

Each **Sculpture** grows its own **Personality LoRA** offline on top of the merged **Talezo Base** using a **Big Five** **Personality Seed** (Openness, Conscientiousness, Extraversion, Agreeableness, Neuroticism). A strong **Moderator** LLM grades simulated Talezo rollouts against that seed, and DPO or GRPO updates bake the behavioral profile into the LoRA weights. Each **Sculpture** writes its own **Peer Primer** only after its **Personality LoRA** is trained.

## Context

- Scripted persona prompts drift, flatten over 6 to 8 hours, and feel theatrical rather than emergent.
- We need an objective way to verify whether a **Personality Seed** actually took root in the weights rather than remaining superficial prompt-following.

## Considered Options

- **Hand-written character sheets in the system prompt:** Rejected. Feels scripted and erodes over long runs.
- **Unstructured custom trait list with no test rubric:** Rejected. Makes it hard to measure whether training shifted actual behavior.
- **Big Five Personality Seed + Moderator + DPO/GRPO:** Selected. Uses an established behavioral framework with standard evaluation rubrics so trained adapters can be tested prompt-free.

## Consequences

- Training runs offline in 2 to 3 iterative rounds: sample rollouts in Talezo -> **Moderator** scores/ranks candidates against the **Personality Seed** and Talezo quality -> update **Personality LoRA** via DPO or GRPO.
- Validation removes all persona instructions and tests each **Personality LoRA** on held-out Talezo situations scored by a blind Big Five behavioral judge.
- **Peer Primers** are generated post-training from the finished **Personality LoRAs**, so each **Sculpture** introduces itself in its own emergent voice.
