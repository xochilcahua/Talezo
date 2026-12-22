# Structural-Only Arbiter Anti-Collapse Guardrails

To prevent 6-hour conversations from collapsing into polite mirror-agreement loops (`henozi`) or repetitive chatter, the **Arbiter** monitors lexical novelty over recent **Turns** and intervenes **only structurally**: shifting speaker selection toward an under-spoken or lower-Agreeableness idle **Sculpture**, or triggering an early **Interruption**. The **Arbiter** never injects scripted topics, hidden prompts, or synthetic text into the conversation.

## Context

- Multi-agent LLM loops commonly drift into repetitive agreement or phatic filler over multi-hour runs.
- Injecting hidden topic prompts violates the artistic rule that all spoken content must emerge from the **Sculptures** themselves (their **Personality LoRAs**, **Peer Primers**, and asymmetric baseline memories).

## Considered Options

- **100% passive Arbiter with no repetition detection:** Rejected. High risk of prolonged polite loops during 6 to 8 hour gallery days.
- **Topic-injection prompts ("Now discuss X"):** Rejected. Makes the conversation artificially steered rather than emergent.
- **Structural-only Arbiter nudges:** Selected. Breaks loops strictly through floor allocation and timing.

## Consequences

- Conversation seeds come purely from starting asymmetry (shared vs private baseline events, **Peer Primers**, and differing Big Five **Personality LoRAs**).
- When repetition rises above a threshold over the last N **Turns**, the **Arbiter** biases next-speaker selection toward an idle **Sculpture** with contrasting temperament or cuts off a repetitive **Turn** early, keeping all spoken text 100% agent-authored.
