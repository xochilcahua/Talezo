# Talking Sculptures / Talezo

A constructed language (**Talezo v1.0**) designed for non-human LLM cognition and a live gallery installation (**Talking Sculptures / After the Last Voice**) in which 6 embodied agents converse in Talezo and progressively disappear over the course of each day.

## Repository Structure

- [`talezo/`](talezo/): **Talezo v1.0 (frozen).** Complete language specification (Markdown + 18-page PDF), 497-root 6-language dictionary and Rosetta Stone, training datasets (35,000 synthetic SFT, 488 curated organic dialogues, 3,000 DPO pairs, 4,000 replay, 2,400 held-out), pure Python 3 stdlib 8-stage evaluation suite, research briefs, and full decision history.
- [`installation/`](installation/): **Talking Sculptures installation design (active).** Vision, sequenced milestone roadmap ([`installation/ROADMAP.md`](installation/ROADMAP.md)), canonical domain glossary, 8 Architecture Decision Records (`docs/adr/0001` through `0008`), and multi-agent loop research.

## Current Workstreams

See [`installation/ROADMAP.md`](installation/ROADMAP.md) for the detailed milestone order and acceptance checks.

- **Workstream A (Teo):** Train and verify the Talezo v1.0 Language LoRA, merge it into the static **Talezo Base**, and fabricate the physical sculptures and 6-channel audio hardware.
- **Workstream B (Alan):** Build the 6-agent conversation layer in TinyTroupe and profile a 6-hour run on a single `Qwen3.5-9B` (8-bit) for the RTX 4060 Ti (16 GB), build the **Arbiter** decision agent, evaluate Kokoro vs MOSS-TTS, and integrate **Personality LoRAs** once the runtime is verified.

## Contribution Workflow

All changes to `main` go through feature branches (or forks) and Pull Requests so both collaborators can review updates and stay aligned. Do not modify `talezo/` directly without explicit agreement; treat it as a frozen v1.0 release.

## Quick Verification (`talezo/`)

```bash
PYTHONDONTWRITEBYTECODE=1 python3 talezo/tooling/build_release_manifest.py --check
PYTHONDONTWRITEBYTECODE=1 python3 talezo/evaluation/run_all_validators.py talezo/datasets/train_organic_curated.jsonl
```
