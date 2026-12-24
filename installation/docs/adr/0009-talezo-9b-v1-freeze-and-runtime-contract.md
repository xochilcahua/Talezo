# Talezo-9B v1.0 Freeze, Naming, Hosting, and Runtime Contract

Workstream A1 is frozen as **`Talezo-9B`** (merged 16-bit BF16 base + `Q4_K_M` GGUF on `Qwen/Qwen3.5-9B`) and **`Talezo-LoRA`** (standalone `r=64`, `lora_alpha=128` PEFT adapter), hosted in a public read-only Google Drive release folder documented in [`../../MODELS.md`](../../MODELS.md).

## Context

- Training `Qwen/Qwen3.5-9B` (`r=64` QLoRA, 2 epochs SFT on ~51k rows + 1 epoch DPO on 3k pairs) achieved `600/600` (100.00%) grammar and plausibility on unseen held-out dialogues, `95.95%` parse on unprompted 12-turn self-play, and `4.67/5` blind audit scores in poetry and political essays.
- A second 2-epoch DPO remediation pass (`v2`) eliminated rare self-quoting (`0/72`) but over-corrected: conflict particle `shi` dropped to `0.00%`, non-`ko` evidentials dropped from `25.8%` to `7.8%`, and free-play grammar dropped from `95.95%` to `81.82%`.
- Unprompted 2-agent testing also revealed an authentic emergent linguistic shift: `Talezo-9B` naturally broadened `shi` from strict intra-speaker `ko`-vs-`no` memory contradiction to general interpersonal and epistemic conflict.
- GitHub blocks model files over 100 MB, and the trained weights already reside in a 5 TB Google Drive workspace.

## Considered Options

- **Ship the `v2` double-DPO checkpoint:** Rejected. Over-suppressed evidential diversity and degraded free-play grammar.
- **Rewrite the Talezo v1.0 spec and retrain from scratch:** Rejected. Disproportionate compute and calendar cost given `100%` held-out and `95.95%` free-play fluency; better to keep `talezo/` v1.0 frozen and document `shi` broadening honestly as an empirical finding.
- **Host weights on Hugging Face Hub vs. Google Drive:** Selected Google Drive (public read-only folder with an explanatory `README.md`) for immediate zero-friction sharing without extra account tooling; weights can be mirrored to Hugging Face later if desired.

## Consequences

- **`Talezo-9B` (`v1`) is frozen** as the static **Talezo Base** for all downstream workstreams (`MODELS.md` links directly to `Talezo-9B-BF16/`, `Talezo-9B-Q4_K_M/`, and `Talezo-LoRA/`).
- **Mandatory Workstream B runtime contract** (detailed in [`../../research/talezo_9b_empirical_findings.md`](../../research/talezo_9b_empirical_findings.md)):
  1. Set `enable_thinking=False` in the Qwen3.5 chat template.
  2. Supply agent context, private memories, and **Peer Primers** in structured **Talezo** (`Speaker / Listener / Context / Memory`), not English prose.
  3. Apply a <2 ms deterministic runtime guard (`validator.py` + reject `<self>ga` / self-`duhisha`, with 1 automatic retry at `temp=0.2`).
- The natural semantic broadening of `shi` is permanently preserved in `research/talezo_9b_empirical_findings.md` as primary material for the project essay.
