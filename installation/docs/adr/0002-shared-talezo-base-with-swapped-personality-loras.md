# Shared Talezo Base with swapped Personality LoRAs

All 4 to 8 **Sculptures** (target: 6) share one **Talezo Base** model on local hardware. Individuality comes from per-**Sculpture** **Personality LoRAs** grown offline via a self-reinforcement loop (random **Personality Seed** traits graded by a **Moderator**), swapped per **Turn** alongside each **Sculpture**'s private context and self-written **Peer Primers**.

## Considered Options

- **Distinct base models per Sculpture (e.g., 6 different model families):** Rejected. Exceeds practical local VRAM for high-quality models and would force shrinking model size, degrading Talezo fluency.
- **Prompt-only personas on a single model:** Rejected. Produces performative, scripted roleplay rather than emergent temperament rooted in weights.
- **Identical weights with asymmetric memory only:** Rejected. Too homogeneous; risks faster convergence into mirror-assent (`henozi`).

## Consequences

- **Merge vs. stack option:** Merging the trained Talezo Language LoRA into the base model weights to form a static **Talezo Base** before training **Personality LoRAs** avoids dual-LoRA weight interference and lets the runtime hot-swap a single adapter per **Turn** (natively supported in vLLM, SGLang, and MLX). The original base model and unmerged Language LoRA remain intact as backups.
- Each **Sculpture** starts a **Daily Run** primed with short **Peer Primers** written by the other **Sculptures** themselves rather than by humans.
