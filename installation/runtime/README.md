# Installation Runtime (`installation/runtime/`)

This folder holds the reference local Python runtime for **Talking Sculptures** ("After the Last Voice").

## Why a Custom Lightweight Python Runtime?

During social primer generation and testing of `Talezo-9B` + the 6 `Personality-LoRAs` (ADR 0009, ADR 0010), we found that a lean pure-Python orchestrator (~250 lines) has major practical advantages over wrapping the models in an English-first agent framework like TinyTroupe:

1. **Native Talezo prompt contract:** `Talezo-9B` requires the 4-line Talezo state block (`Speaker / Listener / Context / Memory`) with `enable_thinking=False` and ignores verbose English persona wrappers (see [`../research/talezo_9b_empirical_findings.md`](../research/talezo_9b_empirical_findings.md)).
2. **Sub-millisecond PEFT LoRA swapping:** Loads `Talezo-9B-BF16` **once** in 4-bit or 8-bit quantization and switches between `sculpture_01` through `sculpture_06` via `model.set_adapter(sid)` with zero reload overhead.
3. **Built-in pre-commit contagion guard:** Runs `../../talezo/evaluation/validator.py` (<2 ms) + a cross-speaker anti-echo check *before* committing any turn to shared `Context:` (Pitfall 4).
4. **Direct hooks for ADRs 0003-0008:** Clean extension points for the async **Arbiter**, **True Cut-Off** interruptions, off-turn boundary **Compaction**, exponential **Disappearance**, and 6-channel real-time TTS without fighting third-party framework abstractions.

Workstream B can expand `minimal_six_sculpture_loop.py` directly or integrate its prompt/adapter/gate logic into TinyTroupe if preferred.

## Quick Start (RTX 4060 Ti / Local CUDA GPU)

1. Download `Talezo-9B-BF16/` and `Personality-LoRAs/` from the Google Drive link in [`../MODELS.md`](../MODELS.md).
2. Install Python dependencies:
   ```bash
   pip install torch transformers peft bitsandbytes accelerate
   ```
3. Run a 12-turn 6-sculpture test conversation in Talezo:
   ```bash
   python3 installation/runtime/minimal_six_sculpture_loop.py \
     --base-model /path/to/Talezo-9B-BF16 \
     --plora-dir /path/to/Personality-LoRAs \
     --quant 4bit \
     --turns 12 \
     --out test_session.jsonl
   ```
   Pass `--quant 8bit` to profile 8-bit VRAM usage (Milestone B1), and optionally `--allow-shi-linker` to enable Path 1 Spoken Talezo mode (`../research/talezo_linguistic_drift_and_evolution.md`).
