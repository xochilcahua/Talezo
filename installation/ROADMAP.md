# Installation Roadmap and Milestones

This document defines the sequence of milestones, acceptance checks, and component boundaries for the **Talking Sculptures** ("After the Last Voice") installation. All architectural constraints live in [`docs/adr/`](docs/adr/) (`0001` through `0010`) and [`GLOSSARY.md`](GLOSSARY.md).

## Component Overview

### Multi-Agent Conversation Layer (Custom Python Runtime or TinyTroupe)
The conversation runtime manages 6 embodied **Sculptures** sharing one loaded base model (`Talezo Base`) with per-**Sculpture** private context, shared room transcript, **Peer Primers**, and hot-swapped **Personality LoRAs** (ADR 0001, ADR 0002). A minimal standalone reference runtime is already provided in [`runtime/minimal_six_sculpture_loop.py`](runtime/minimal_six_sculpture_loop.py) (single-base PEFT adapter swapping, native 4-line Talezo prompt contract, `peer_primers.json` loading, and `<2 ms` pre-commit grammar/anti-echo gating). Workstream B can expand this custom Python runtime directly (recommended for native Talezo prompt fidelity and minimal RAM/VRAM overhead) or integrate the same prompt/adapter contract into **TinyTroupe**.

### Arbiter (Lightweight Decision Model)
The **Arbiter** is a fast, compact local decision model (~0.8B to 3B parameters, such as a small Qwen, Gemma, or compact classifier/router) running asynchronously while the current **Turn** plays aloud (ADR 0004). It does not author dialogue; it outputs structured control decisions:
- Which active **Sculpture** speaks next (never selecting a disappeared **Sculpture**).
- Pause length in seconds (scaling naturally with the number of active voices, ADR 0005).
- Whether to trigger a **True Cut-Off** **Interruption** and at which word (ADR 0004).
- When to run off-turn **Compaction** for an idle **Sculpture** at a topic boundary while withholding the floor (ADR 0003).
- Structural anti-collapse nudges when repetition spikes, strictly by shifting speaker selection or timing without injecting prompts (ADR 0007).

---

## Workstream A (Teo): Language Model & Physical Installation

1. **A1 — Talezo v1.0 Language LoRA & Base Merge (`DONE` — Frozen as `Talezo-9B` & `Talezo-LoRA`)**
   - Trained `Talezo-LoRA` (`r=64`, `lora_alpha=128` on `Qwen/Qwen3.5-9B`: 2 epochs SFT on ~51k rows + 1 epoch DPO on 3k pairs) and merged it into the static **`Talezo-9B`** base (`Talezo-9B-BF16` + `Talezo-9B-Q4_K_M`).
   - **Verified benchmarks:** `600/600` (100.00%) parse and plausibility on unseen held-out dialogues; `95.95%` parse on free 12-turn self-play; `88.40%` parse and Layer 2 + Layer 6 PASS across 12 genres (`4.67/5` blind audit in poetry and political essays).
   - **Downloads & prompting guide:** See [`MODELS.md`](MODELS.md) for the shared Google Drive links and [`research/talezo_9b_empirical_findings.md`](research/talezo_9b_empirical_findings.md) for required Talezo `Speaker / Listener / Context / Memory` prompting format, runtime guard, and the emergent `shi` broadening observation.
2. **A2 — Physical Sculptures & 6-Channel Audio Hardware**
   - Fabricate the 6 sculptures, speakers, amplifiers, and discrete 6-channel audio routing (7.1 USB sound card or Arduino line-level relay router, ADR 0008).

---

## Workstream B (Alan): Multi-Agent Runtime, Arbiter, TTS, and Personalities

Execute these milestones **in order** so each layer is verified before adding the next:

### Milestone B1 — Multi-Agent Conversation Layer & 6-Hour Memory Profile
- **Goal:** Build the 6-agent conversation loop (expanding [`runtime/minimal_six_sculpture_loop.py`](runtime/minimal_six_sculpture_loop.py) directly or via TinyTroupe) with shared/private memory, **Compaction**, clean-slate **Daily Resets**, and exponential **Disappearance** (ADRs 0003, 0005).
- **Test setup:** Run a full **6-hour continuous session** using a **single shared `Qwen3.5-9B` model at 8-bit quantization** (swapping contexts across the 6 agents, before Talezo Base is plugged in).
- **Required measurements:** Log peak and steady-state memory split clearly into:
  1. **GPU VRAM** (model weights + KV cache + runtime overhead)
  2. **System RAM** (host process, TinyTroupe state, transcripts)
  3. **User / per-agent context memory** (token count and compaction frequency over hours 1 through 6)
- **Exit check:** Confirm whether 8-bit `Qwen3.5-9B` fits comfortably on the target **RTX 4060 Ti (16 GB VRAM)** with headroom for 6 small LoRAs, the **Arbiter**, and TTS (or record the exact point where 4-bit quantization is needed), and verify that any 5-paragraph **Mid-Term Window** stays coherent through hour 6.

### Milestone B2 — Arbiter Decision Model & Lead-Time Buffer
- **Goal:** Integrate the lightweight **Arbiter** decision model to govern next-speaker selection, short pauses, **True Cut-Off** **Interruptions**, off-turn boundary **Compaction**, structural anti-collapse, and the **Lead-Time Buffer** (ADRs 0003, 0004, 0007).
- **Exit check:** Verify zero dead-air stalls over a multi-hour run, confirm interrupted agents receive only the spoken prefix (`...`) in shared context while retaining the unsaid remainder privately, and confirm repetition loops break structurally without prompt injection.

### Milestone B3 — TTS Evaluation (Kokoro vs MOSS-TTS)
- **Goal:** Once Milestones B1 and B2 are stable, test replacing **Kokoro-82M** with **MOSS-TTS** (e.g., `MOSS-TTS-Nano-100M` on CPU and quantized `MOSS-TTS-Realtime` on GPU) alongside the running LLM + **Arbiter** on the 16 GB VRAM budget (ADR 0008).
- **Exit check:** Compare voice naturalness, phonetic rendering of Talezo words, synthesis latency (real-time factor), and combined VRAM/RAM footprint.

### Milestone B4 — Personality LoRAs & Social Primers (`DONE` — Published) & Full End-to-End Integration
- **Personality LoRAs (`DONE` by Teo):** All 6 thin (`r=16`) **Personality LoRAs** (`sculpture_01` through `sculpture_06`) have been grown natively in Talezo on top of `Talezo-9B-BF16` (2-round Hybrid Moderator + all-vs-all contrastive DPO) and published in [`MODELS.md`](MODELS.md) (`Personality-LoRAs/`). Mean prompt-free grammar reached `88.1%` (above base `Talezo-9B` at `86.7%`) with `97.7%` unique cross-sculpture replies; see [`research/personality_growth_empirical_findings.md`](research/personality_growth_empirical_findings.md).
- **Interactive Social Primers & Personal Diaries (`DONE` by Teo, ADR 0010):** All 6 sculptures met across 15 pairwise encounters (120 turns) and 1 organic 24-turn group session, then wrote 30 variable-length Talezo **Personal Diaries** (`peer_primers.json`: `28/30` hard-pass, `30/30` unique) plus an initial volubility snapshot (`group_volubility_stats.json`) and full archive (`social_primer_transcripts.jsonl`), all published inside `Personality-LoRAs/`.
- **Remaining in B4 (Integration):** Run full 6-hour end-to-end integration tests in TinyTroupe swapping the 6 published **Personality LoRAs** and `peer_primers.json` on top of `Talezo-9B` with the **Arbiter**, pre-commit grammar/anti-echo gate (Pitfall 4), and real-time 6-channel audio.
