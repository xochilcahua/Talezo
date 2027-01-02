# Installation Context (`CONTEXT.md`)

## 1. Vision

**Talking Sculptures** ("After the Last Voice") is a live gallery installation in which 4 to 8 embodied language-model agents (target: 6) hold continuous, unscripted conversations in **Talezo** throughout a 6 to 8 hour gallery day (minimum 4 hours).

During each **Daily Run**, the **Sculptures** undergo progressive, unannounced **Disappearance** one by one, until the last remaining voice is left alone. Every **Daily Run** is performed as their first and last day of life: they begin knowing who each other is through their **Peer Primers**, **Personality LoRAs**, and shared baseline history, and retain zero memory of previous days.

Human visitors hear the sculptures speak aloud in the room through synthetic voices, and may optionally read translated excerpts, while the agents themselves converse purely as language models with distinct, weight-level personalities.

## 2. Core design principles

- **Text-to-text agents, TTS-only room audio.** Sculptures exchange text inside the host runtime. Text-to-speech (`TTS`) is an output-only loudspeaker layer for gallery visitors. There are no live microphones, no ASR (`Whisper`), and no room sensors feeding back into the agents.
- **Emergent personalities in weights, not scripted personas.** All sculptures share one **Talezo Base**. Individuality comes from per-sculpture **Personality LoRAs** grown offline through a self-reinforcement loop from small random **Personality Seeds** graded by a **Moderator**, plus private session memory and **Peer Primers** written by the sculptures themselves.
- **No puppeting, no scripted arcs, no forced grief.** The runtime must never steer conversation topics, enforce a multi-hour "thematic arc," script farewells, or inject artificial mourning prompts when sculptures disappear. Real conversations wander, loop, and stall naturally. Engineering fixes target mechanical runtime defects (hallucinated roommates, leaked code tokens, 3rd-person self-reference bugs, fossilized memory pinning), never narrative steering.
- **Progressive Disappearance and clean-slate daily performance.** Sculptures vanish one by one during a **Daily Run** without announcement or scripted farewells. **Daily Resets** carry zero memory across days so the community never learns that it reunites tomorrow.
- **Organic 6-speaker room dynamics with Lead-Time Buffer.** A lightweight local **Arbiter** runs asynchronously during playback to decide who speaks next, short pauses (seconds, never minutes), **True Cut-Off** **Interruptions**, and off-turn **Compaction**. A configurable **Lead-Time Buffer** starts text generation ahead of room playback so compute jitter never stalls gallery audio.
- **Mid-term readability over perfect full-day recall.** Over a 6 to 8 hour run, **Arbiter**-scheduled **Compaction** preserves **Mid-Term Window** coherence: any 5-paragraph stretch a visitor reads or overhears must feel grounded, fluid, and intelligible on its own, even if themes recur across the full day.

## 3. Boundary with `../talezo/`

- **Owned by `../talezo/`:** The Talezo v1.0 language specification, 497-root lexicon, training datasets, and 8-stage evaluation suite. Treat `../talezo/` as a frozen upstream dependency.
- **Owned by `installation/`:** Multi-sculpture inference architecture, **Personality LoRA** reinforcement loop, **Arbiter** scheduling and **Lead-Time Buffer**, **Disappearance** lifecycle, **Compaction** and **Daily Reset** lifecycle, **TTS Queue** and 6-channel audio routing, and physical sculpture hardware or electronics.
