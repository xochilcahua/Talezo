# Talezo-9B v1.0 Model Release (`MODELS.md`)

This document links to the frozen v1.0 trained weights for **Talking Sculptures / Talezo**, hosted on Google Drive (public read-only: anyone with the link can view and download).

**Google Drive Release Folder:** https://drive.google.com/drive/folders/1O1NFoJoJ_euT5sowO4w8sY5rB8OQxY8_

## Included Artifacts

| Folder Name | Type | Base Model | Intended Use |
|---|---|---|---|
| **`Talezo-9B-BF16/`** | Merged 16-bit safetensors (~18 GB) | `Qwen/Qwen3.5-9B` | Official frozen **Talezo Base** for downstream **Personality LoRA** training (Workstream B4) or custom quantization (`Q8_0`, AWQ, EXL2). |
| **`Talezo-9B-Q4_K_M/`** | 4-bit GGUF (~5.8 GB) + `Modelfile` | `Qwen/Qwen3.5-9B` | Ready-to-run quantized **Talezo Base** for local RTX 4060 Ti (16 GB VRAM) inference via Ollama or `llama.cpp`. |
| **`Talezo-9B-LoRA/`** | Standalone PEFT LoRA adapter (`r=64`, `lora_alpha=128`) | `Qwen/Qwen3.5-9B` | Unmerged Talezo v1.0 language adapter (all 7 attention + MLP projections) for attaching directly to `Qwen/Qwen3.5-9B`. |

## Verified Benchmarks (`Talezo-9B` v1.0)

- **600 unseen held-out dialogues (`temp=0.0`):** `600/600` (**100.00%**) hard grammar parse, `600/600` (**100.00%**) valency plausibility, `397/600` (`66.17%`) exact match.
- **30 diverse genres (`temp=0.45`, 12 genres):** `88.40%` parse, `100%` genderless, `4/4` GF(16) checked hex, `9/9` backtick codes, **Layer 2 PASS**, **Layer 6 PASS**, `4.67/5` blind audit scores in poetry and political essays.
- **Unprompted 2-agent 12-turn self-play (`temp=0.45`):** `95.95%` parse, **Layer 2 PASS**, **Layer 5 PASS** (`92.9%` Q&A adjacency, `0%` pronoun echo).

## Required Runtime Notes

Before plugging `Talezo-9B` into TinyTroupe or any live loop, read [`research/talezo_9b_empirical_findings.md`](research/talezo_9b_empirical_findings.md):
1. **Disable thinking mode (`enable_thinking=False`)** in the Qwen3.5 chat template so `<think>` tags never leak into Talezo turns.
2. **Use Talezo state blocks (`Speaker / Listener / Context / Memory`), not English prose**, when supplying private memories or **Peer Primers**.
3. **Recommended inference temperature:** `0.45` (with a <2 ms deterministic runtime guard using `../talezo/evaluation/validator.py` and 1 automatic retry at `temp=0.2` if a turn fails grammar or self-quotes).
