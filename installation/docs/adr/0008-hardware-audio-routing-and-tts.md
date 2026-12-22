# Exhibition Hardware, 6-Channel Audio Routing, and TTS Stack

The live gallery runtime targets a single local Linux machine with an **RTX 4060 Ti (16 GB VRAM)** running one shared 4-bit **Talezo Base**, hot-swapped **Personality LoRAs**, a lightweight **Arbiter**, and real-time multi-channel **TTS Queue** output into 6 discrete physical loudspeakers. Any translated visitor display is strictly decoupled as an optional read-only feed from the shared transcript log.

## Context

- Real-time spatial audio across 6 physical sculptures is mandatory for exhibition (offline WAV exports are only for lab review).
- A 16 GB VRAM budget must comfortably hold the base LLM + KV cache + 6 small LoRA adapters + lightweight **Arbiter** + TTS without stalling over 6 to 8 hours.
- Kokoro-82M was used to validate Talezo phonology and fits easily in VRAM/CPU, but its voice naturalness is under review; natural, fast, phoneme-capable local alternatives (such as MOSS-TTS variants) should be evaluated before final exhibition lock.

## Considered Options

- **14B+ base model on 16 GB VRAM:** Rejected. Leaves too little VRAM safety margin for KV cache, LoRA swapping, **Arbiter**, and TTS during long runs.
- **Qwen3.5-9B (4-bit) [Primary] / Gemma 4 12B (4-bit QAT) [Runner-up]:** Selected. `Qwen3.5-9B` (~7.5-9 GB with 8K-16K context, ~35-45 tok/s) leaves ~7-8 GB headroom for 6 LoRAs, **Arbiter**, and either Kokoro or quantized MOSS-TTS-Realtime. `Gemma 4 12B` (~8.5-9.5 GB, ~25-35 tok/s) fits cleanly with Kokoro or CPU MOSS-TTS-Nano.
- **6-channel physical routing options (both viable):**
  - **7.1 USB audio interface (~$30-$40) -> 6 mono Class-D amp boards -> 6 speakers:** Native Linux ALSA/PipeWire 6-channel output with zero relay clicks and full overlap support.
  - **2-channel audio interface + Arduino line-level relay/mux router -> 6 mono Class-D amp boards -> 6 speakers:** Feasible since only 1 voice (or briefly 2 during an **Interruption**) plays at a time; requires a ~20 ms software fade-to-silence before switching to avoid speaker pops.

## Consequences

- Language LoRA training runs in Colab (or cloud GPU) at sufficient capacity (e.g., rank 32-64 across attention and MLP layers), merges into the **Talezo Base**, and deploys quantized to 4-bit on the RTX 4060 Ti.
- TTS engine selection remains an open benchmark task (Kokoro-82M baseline vs MOSS-TTS-Nano/Realtime and other natural phoneme-capable local TTS models) prior to final gallery lock.
- Physical audio wiring can proceed with either the 7.1 USB sound card (simplest, click-free) or the Arduino line-level router depending on final sculpture electronics.
