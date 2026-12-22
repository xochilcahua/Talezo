# Text-to-text agents with TTS-only room output

Sculptures exchange **Turns** strictly as text inside the host runtime, while text-to-speech (**TTS Queue**) serves solely as an output loudspeaker layer for human gallery visitors. There are no live microphones, no automatic speech recognition (Whisper), and no room sensors feeding back into the agents.

## Considered Options

- **Full acoustic loop (TTS -> gallery air -> microphones -> Whisper -> LLM):** Rejected. Adds hardware fragility, acoustic feedback loops, latency, and recognition errors across 6 speakers without improving conversational quality; visitors cannot tell whether agents "hear" via microphones or text.

## Consequences

- Talezo's acoustic robustness (benchmarked on Kokoro -> room noise -> Whisper in `../talezo/`) remains its phonological origin and guarantees clear spoken output through loudspeakers, but the live runtime never needs ASR decoding or error-recovery delays.
- The **Scheduler** has exact, zero-latency access to the clean text of every **Turn** and exact playback progress in the **TTS Queue**, which makes deliberate **Interruptions** clean to implement.
