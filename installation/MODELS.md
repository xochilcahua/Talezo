# Talezo-9B v1.0 & Personality LoRAs Model Release (`MODELS.md`)

This document links to the frozen v1.0 trained language models and per-sculpture Personality LoRAs for **Talking Sculptures / Talezo**, hosted on Google Drive (public read-only: anyone with the link can view and download).

**Google Drive Release Folder:** https://drive.google.com/drive/folders/1O1NFoJoJ_euT5sowO4w8sY5rB8OQxY8_

## Included Artifacts

| Folder Name | Type | Base Model | Intended Use |
|---|---|---|---|
| **`Talezo-9B-BF16/`** | Merged 16-bit safetensors (~18 GB) | `Qwen/Qwen3.5-9B` | Official frozen **Talezo Base** for attaching **Personality LoRAs** or custom quantization (`Q8_0`, AWQ, EXL2). |
| **`Talezo-9B-Q4_K_M/`** | 4-bit GGUF (~5.8 GB) + `Modelfile` | `Qwen/Qwen3.5-9B` | Ready-to-run quantized **Talezo Base** for local RTX 4060 Ti (16 GB VRAM) inference via Ollama or `llama.cpp`. |
| **`Talezo-LoRA/`** | Standalone PEFT LoRA adapter (`r=64`, `lora_alpha=128`) | `Qwen/Qwen3.5-9B` | Unmerged Talezo v1.0 language adapter (all 7 attention + MLP projections) for attaching directly to stock `Qwen/Qwen3.5-9B`. |
| **`Personality-LoRAs/`** | 6 thin PEFT LoRA adapters (`r=16`, `lora_alpha=32`) + `personality_seeds.json` + `peer_primers.json` + `group_volubility_stats.json` + `social_primer_transcripts.jsonl` | **`Talezo-9B-BF16`** | Per-sculpture **Personality LoRAs** (`sculpture_01` through `sculpture_06`) grown natively in Talezo v1.0, plus their self-written Talezo **Personal Diaries** (`peer_primers.json`, `28/30` hard-pass, `30/30` unique) and encounter transcripts (ADR 0010). Attach on top of `Talezo-9B-BF16` (NOT stock Qwen). |

## Verified Benchmarks

- **`Talezo-9B` v1.0:** `600/600` (**100.00%**) hard grammar parse and plausibility on unseen held-out dialogues; `95.95%` parse on free 12-turn self-play; `88.40%` parse and Layer 2 + Layer 6 PASS across 12 genres (`4.67/5` blind audit in poetry and political essays).
- **6 Round 2 `Personality-LoRAs` (prompt-free, 60 scenarios each):** **`88.1%`** mean hard-pass grammar (higher than unadapted `Talezo-9B` at `86.7%`, up to `91.7%` on `ruva` and `puhi`), **`97.7%`** unique cross-sculpture replies, `3x` lexical divergence gain (`0.043 -> 0.132`), and `4/6` strictly blind 6-way portfolio attribution (`4x` random chance). Full analysis in [`research/personality_growth_empirical_findings.md`](research/personality_growth_empirical_findings.md).
- **Interactive Social Primers & Personal Diaries (`peer_primers.json`):** `28/30` (**93.3%**) strict hard-pass grammar and `30/30` (**100%**) unique, asymmetric Talezo peer impressions grounded in 15 pairwise encounters and 1 group session (`social_primer_transcripts.jsonl`).

## Required Runtime Notes

Before plugging `Talezo-9B` and `Personality-LoRAs` into TinyTroupe or any live loop, read [`research/talezo_9b_empirical_findings.md`](research/talezo_9b_empirical_findings.md):
1. **Disable thinking mode (`enable_thinking=False`)** in the Qwen3.5 chat template so `<think>` tags never leak into Talezo turns.
2. **Use Talezo state blocks (`Speaker / Listener / Context / Memory`), not English prose**, when supplying private memories or **Peer Primers**.
3. **Gate every turn BEFORE committing to shared `Context:`:** Run `../talezo/evaluation/validator.py` (<2 ms) plus a cross-speaker anti-echo check (up to 4 retries, falling back to `temp=0.2`). Unfiltered malformed tokens or echoes in shared `Context:` trigger contagion across subsequent turns (see Pitfall 4 in `research/talezo_9b_empirical_findings.md`).
