# Async Arbiter Scheduler, Lead-Time Buffer, and True Cut-Off Interruptions

A lightweight local **Arbiter** (~0.8B to 3B) governs turn-taking asynchronously while the current **Turn**'s audio plays, outputting `{next_speaker, delay_s, interrupt}` (plus off-turn **Compaction** triggers). To prevent compute or TTS jitter from stalling gallery audio, text generation and **TTS Queue** synthesis start ahead of physical room playback by a configurable **Lead-Time Buffer**. When an **Interruption** fires, it is a true cut-off in both audio and shared transcript.

## Context

- The room has 4 to 8 **Sculptures** (target: 6) and must feel like an organic group conversation with short pauses (seconds, never minutes) and occasional **Interruptions**.
- Because **Sculptures** have no microphones or room sensors (ADR 0001), gallery audio playback is strictly downstream of the text loop.
- On a single local 16 GB GPU (RTX 4060 Ti), occasional latency spikes from LoRA swapping, **Compaction**, or longer **Turns** must not create dead air in the room.

## Considered Options

- **5-way self-bidding across all idle Sculptures each Turn:** Rejected. Adds 5 extra forward passes per **Turn**, increasing latency and complexity on a single 16 GB GPU.
- **Purely random timer or round-robin scheduling:** Rejected. Produces robotic turn-taking that ignores conversational momentum, addressed speakers, and natural interruption opportunities.
- **Zero-buffer strict lockstep playback:** Rejected. Any single slow generation or compaction cycle leaks directly into the room as an unnatural pause.
- **Fake audio-overlap Interruptions (both full Turns enter shared transcript):** Rejected. Performing a cut-off in audio that never happened in the text context is dishonest and prevents the interrupted **Sculpture** from knowing it was cut off or referencing that event later.

## Consequences

- **Lead-Time Buffer** acts as a dynamic shock absorber: if the pipeline runs faster than real-time (target), the buffer stays small (seconds); if a given model configuration drifts by `d` minutes per hour over an `H`-hour **Daily Run**, starting generation `d * H + margin` ahead of room opening guarantees smooth playback through closing without pre-recording the show.
- On a true cut-off **Interruption**, the **TTS Queue** stops the interrupted **Sculpture**'s audio at the exact cut-off word, only the spoken prefix (`...`) is committed to the shared transcript, and the unsaid remainder stays private (`renoyu`) to the interrupted **Sculpture** so it can genuinely acknowledge or revisit the interruption.
