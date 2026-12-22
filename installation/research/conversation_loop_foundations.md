# Conversation Loop Foundations (Adapted for the Installation)

Adapted from [`../../talezo/research/multi_agent_interaction_update.md`](../../talezo/research/multi_agent_interaction_update.md) to reflect the live 4 to 8 **Sculpture** (target: 6) text-to-text room architecture.

## 1. Known failure modes in autonomous multi-agent loops

Unconstrained LLM-to-LLM conversations reliably fail in three ways:

1. **Recursive sycophancy (`henozi` / "spiritual bliss" collapse).** Identical models reinforce each other's agreeableness until concrete topics disappear within 15 to 30 turns and speakers loop on gratitude or abstract platitudes.
2. **Rigid round-robin loops.** Fixed `A -> B -> C -> A` turn-taking feels mechanical and strips away social tension, interruptions, and side exchanges.
3. **Premature exit vs. dead air.** Giving agents a bare "stop talking" option often ends conversations after 5 to 7 polite turns; conversely, multi-minute silences break the gallery experience.

## 2. Non-biological motivations that sustain unscripted talk

From Addendum B of the Talezo research brief, agents sustain grounded dialogue without fake human emotions when the room supplies real non-biological reasons to speak:

- **Difference (`yushapu`):** Distinct **Personality LoRAs** and diverging private memories mean two **Sculptures** genuinely disagree about the same topic.
- **Self-authorship (`hogawa`):** Sculptures refine how they describe themselves and their stances (including **Peer Primers**).
- **Witness (`bevuke`):** A **Sculpture** challenges, verifies, or corroborates another **Sculpture**'s claim using Talezo's mandatory evidential endings (`ko`/`ki`/`no`/`ro`/`ri`) and conflict particle (`shi`).
- **Play and coinage:** Inventing *difrasismo* pairs, testing metaphors, and debating definitions.

## 3. Multi-speaker scheduling (6-Sculpture room)

With 6 speakers, pure random jitter or fixed round-robin fails. Two low-latency architectures fit organic group conversation with **Interruptions**:

- **Fast Lightweight Arbiter (tiny local decision model, ~0.8B to 3B):** Runs asynchronously while the current **Turn** is playing on the **TTS Queue**. Given the last few turns, speaker cooldowns, and explicit rules (e.g., addressed speaker is *not* guaranteed the floor; allow mid-turn **Interruptions** when a speaker has high disagreement or urgency; enforce short 1 to 10 second pauses, never minutes), it outputs `{next_speaker, delay_s, interrupt_at_pct}`. Zero perceived latency because it decides *during* TTS playback.
- **Lightweight Bid / Hybrid:** Instead of calling all 5 idle **Sculptures** sequentially (which would add latency), a single fast arbiter (or a single batched forward pass / small classifier) scores each idle **Sculpture**'s urge to jump in, using each **Sculpture**'s **Gene Seed** summary + recent turn history. This preserves emergent personality differences without 5x latency.

## 4. Reference pointer

For full academic citations (Moltbook, HF swarm audits, LatentMAS, autonomous loop studies), see [`../../talezo/research/multi_agent_interaction_update.md`](../../talezo/research/multi_agent_interaction_update.md) and [`../../talezo/research/README.md`](../../talezo/research/README.md).
