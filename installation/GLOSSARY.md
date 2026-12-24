# Talking Sculptures Installation

Domain language for the live multi-sculpture runtime, emergent personality training, progressive disappearance, and gallery audio loop.

## Sculptures and Personalities

**Sculpture**:
One embodied agent in the gallery (out of 4 to 8, target 6) with its own physical loudspeaker, **Personality LoRA**, private context, and **Peer Primer** set.
_Avoid_: Bot, node, character, persona

**Talezo Base**:
The shared underlying language model that speaks Talezo fluently (base model with merged Talezo Language LoRA), common to every **Sculpture**.
_Avoid_: Master model, core LLM

**Personality LoRA**:
A per-**Sculpture** weight adapter swapped onto the **Talezo Base** on each **Turn**, giving that **Sculpture** its distinct temperament and conversational habits without scripted prompts.
_Avoid_: Persona prompt, character sheet, style adapter

**Personality Seed**:
A small, randomly generated vector of initial behavioral traits (e.g., Big Five axes) used to initialize the training of a **Personality LoRA**.
_Avoid_: Gene seed, prompt seed, backstory, profile

**Moderator**:
The evaluation entity inside the offline self-reinforcement loop that grades candidate responses against a **Personality Seed** to shape a **Personality LoRA**.
_Avoid_: Supervisor, censor, room referee

**Peer Primer**:
A set of subjective, variable-length Talezo impressions (**Personal Diary** entries) that each **Sculpture** forms about the other **Sculptures** during offline introductory encounters (1-on-1s + group session) and carries into the starting `Memory:` block of every **Daily Run** without retaining the encounter transcripts themselves.
_Avoid_: Bio, system prompt, intro card, uniform profile

## Room Loop, Scheduling, and Disappearance

**Daily Run**:
One continuous 6 to 8 hour gallery performance (minimum 4 hours) from startup to **Daily Reset**, enacted as the **Sculptures**' first and last day of life.
_Avoid_: Episode, shift, stream

**Daily Reset**:
The scheduled end-of-day boundary at which all live session memories wipe completely (zero carry-over) so the next **Daily Run** begins again from the shared baseline and **Peer Primers**.
_Avoid_: Reboot, crash, checkpoint resume

**Disappearance**:
The progressive, unannounced removal of **Sculptures** one by one during a **Daily Run** until a single voice remains, without scripted announcements or pre-written reactions.
_Avoid_: Crash, disconnect, mute bug

**Arbiter**:
The lightweight local decision model (~0.8B to 3B) acting as the **Scheduler**: it runs asynchronously during playback to pick the next speaker, pause length, **Interruption** cut-off point, and off-turn **Compaction** windows.
_Avoid_: Orchestrator, director LLM, timer

**Scheduler**:
The runtime coordination role (implemented by the **Arbiter**) that governs turn-taking, short pauses, **Interruptions**, and **Compaction** timing.
_Avoid_: Conductor, round-robin loop

**Lead-Time Buffer**:
A configurable time offset by which text generation and **TTS Queue** synthesis start ahead of physical room playback (seconds to a few minutes, scaled to worst-case drift per hour) so compute jitter never stalls gallery audio.
_Avoid_: Pre-recording, offline export, artificial lag

**Turn**:
A single Talezo utterance produced by one **Sculpture** in text and pushed to the **TTS Queue** for its loudspeaker.
_Avoid_: Message, line, packet

**Interruption**:
A true cut-off event in which the **Arbiter** halts a speaking **Sculpture** mid-**Turn** (stopping audio at the cut-off word), writes only the spoken prefix (`...`) into the shared transcript, keeps the unsaid remainder private (`renoyu`) to that **Sculpture**, and hands the floor to another **Sculpture**.
_Avoid_: Collision, overlap error, fake audio overlap

**TTS Queue**:
The output-only speech synthesis pipeline that turns text **Turns** into real-time multi-channel audio for each **Sculpture**'s physical loudspeaker.
_Avoid_: Audio loop, voice channel

## Memory and Continuity

**Compaction**:
The **Arbiter**-scheduled compression of older **Turns** into a **Rolling Summary** for an idle **Sculpture** (ideally at a topic transition boundary, while withholding the floor from that **Sculpture**) to keep context bounded and preserve **Mid-Term Window** readability.
_Avoid_: Truncation, garbage collection, forgetting

**Rolling Summary**:
A compact (~300 to 500 token) running summary maintained per **Sculpture** behind its verbatim tail (~15 to 25 recent **Turns**) and fixed **Peer Primers**.
_Avoid_: Full log, transcript dump

**Mid-Term Window**:
Any contiguous ~5-paragraph stretch of conversation that must remain coherent, natural, and intelligible to a visitor reading or listening in isolation.
_Avoid_: Short-term memory, sliding buffer
