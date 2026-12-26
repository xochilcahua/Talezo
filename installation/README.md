# Talking Sculptures: Installation

This folder holds the design, domain model, architecture decisions, and milestone roadmap for the **Talking Sculptures** ("After the Last Voice") gallery installation.

It is a sibling project to [`../talezo/`](../talezo/). The Talezo v1.0 language specification, lexicon, datasets, and evaluation suite live in `talezo/` as a frozen upstream dependency. Everything about how the 6 sculptures run on local hardware, develop emergent personalities, schedule multi-speaker conversations, undergo progressive disappearance, manage 6 to 8 hour daily sessions, and render real-time spatial speech lives here.

## Roadmap and Workstreams

See [`ROADMAP.md`](ROADMAP.md) for the full milestone sequence, memory profiling targets, and exit checks.

| Workstream | Owner | Sequence & Scope |
|---|---|---|
| **A1. Talezo Language LoRA & Base Merge (`DONE`)** | Teo | Frozen **`Talezo-9B`** (merged BF16 + `Q4_K_M` GGUF) and **`Talezo-LoRA`** (`600/600` held-out). See [`MODELS.md`](MODELS.md). |
| **A2. Physical Sculptures & Audio Hardware** | Teo | Sculpture fabrication, loudspeakers, amplifiers, and 6-channel physical audio routing. |
| **B1. Multi-Agent Layer & 6h Profile** | Alan | 6-agent conversation layer (expanding [`runtime/`](runtime/) directly or via TinyTroupe) + full 6-hour run on a single `Qwen3.5-9B` / `Talezo-9B` with VRAM, RAM, and context memory profiling for RTX 4060 Ti (16 GB). |
| **B2. Arbiter Decision Model** | Alan | Lightweight local decision model (**Arbiter**) for turn selection, **True Cut-Off** **Interruptions**, off-turn **Compaction**, anti-collapse, and **Lead-Time Buffer**. |
| **B3. TTS Evaluation (Kokoro vs MOSS-TTS)** | Alan | Benchmark replacing Kokoro-82M with MOSS-TTS (naturalness, latency, VRAM/RAM fit) after B1 and B2 pass. |
| **B4. Personality LoRAs & Social Primers (`DONE`) & Integration** | Teo (LoRAs + Primers) / Alan (Integration) | 6 Round 2 `r=16` **Personality LoRAs** (`88.1%` prompt-free grammar, `97.7%` unique) + 30 self-written Talezo **Personal Diaries** (`peer_primers.json`, `28/30` hard-pass, `30/30` unique) published in [`MODELS.md`](MODELS.md). Next: 6h live runtime integration. |

## Folder Map

- [`CONTEXT.md`](CONTEXT.md): Installation vision, design principles, and boundary with `../talezo/`.
- [`MODELS.md`](MODELS.md): Download links, naming (`Talezo-9B`, `Talezo-LoRA`), and runtime usage notes for the frozen v1.0 model release.
- [`ROADMAP.md`](ROADMAP.md): Sequenced milestones, component explanations, memory profiling targets, and exit checks.
- [`GLOSSARY.md`](GLOSSARY.md): Canonical domain terms for the installation.
- [`AGENTS.md`](AGENTS.md): Working rules for agents and design sessions in this folder.
- [`docs/adr/`](docs/adr/): Architecture Decision Records (`0001` through `0010`) locking the installation architecture:
  - [`0001`](docs/adr/0001-text-to-text-agents-with-tts-only-room-output.md): Text-to-text agents with TTS-only room output
  - [`0002`](docs/adr/0002-shared-talezo-base-with-swapped-personality-loras.md): Shared Talezo Base with swapped Personality LoRAs
  - [`0003`](docs/adr/0003-daily-resets-and-mid-term-window-coherence.md): Daily Resets (zero carry-over) and Arbiter-scheduled Compaction
  - [`0004`](docs/adr/0004-async-arbiter-lead-time-buffer-and-true-cutoff.md): Async Arbiter, Lead-Time Buffer, and True Cut-Off Interruptions
  - [`0005`](docs/adr/0005-progressive-disappearance-after-the-last-voice.md): Progressive Disappearance ("After the Last Voice")
  - [`0006`](docs/adr/0006-big-five-personality-seed-and-rl-loop.md): Four-block empirical Personality Seed and native-Talezo RL growth loop
  - [`0007`](docs/adr/0007-structural-arbiter-anti-collapse.md): Structural-only Arbiter anti-collapse guardrails
  - [`0008`](docs/adr/0008-hardware-audio-routing-and-tts.md): Exhibition hardware (RTX 4060 Ti 16 GB), 6-channel audio routing, and TTS stack
  - [`0009`](docs/adr/0009-talezo-9b-v1-freeze-and-runtime-contract.md): `Talezo-9B` & `Talezo-LoRA` v1.0 freeze, Google Drive release, and Workstream B runtime contract
  - [`0010`](docs/adr/0010-interactive-social-primers-and-personal-diaries.md): Interactive Social Primers (Personal Diaries) and organic group volubility
- [`runtime/`](runtime/): Standalone minimal 6-sculpture Python runtime ([`minimal_six_sculpture_loop.py`](runtime/minimal_six_sculpture_loop.py)) demonstrating single-base `Talezo-9B` loading, <1 ms PEFT `Personality-LoRA` hot-swapping, `peer_primers.json` memory loading, and pre-commit grammar/anti-echo gating.
- [`personality_training/`](personality_training/): Empirical 4-block Personality Seed generator, 60-scenario Talezo bank, and deterministic Part A Moderator.
- [`research/`](research/): Empirical findings (`talezo_9b_empirical_findings.md`, `personality_growth_empirical_findings.md`, `talezo_linguistic_drift_and_evolution.md`), personality architecture research (`personality_architecture_research.md`), and multi-agent loop foundations (`conversation_loop_foundations.md`).

Remaining implementation folders (`hardware/`, `essay/`) will be added as audio schematics and documentation are finalized.
