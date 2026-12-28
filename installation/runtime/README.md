# Talking Sculptures Core Runtime

Pure-English, modular Python runtime for the **Talking Sculptures** (*After the Last Voice*) installation.
It wraps the frozen `../../talezo/` v1.0 validator (zero edits to `talezo/`) and powers live 6-hour gallery runs, Colab L4/A100 accelerated simulations, hardware profiling, and post-day context-aware translation.

## Modules

- `config.py` -- Configuration schema, validation, presets, and content-addressed `ConfigStore`.
  - Defaults: `prompt_format = "talezo"`, `spoken_mode = True`, `memory.on_stall = "keep_memory"`, `memory.notice_absence_s = 1800`, `disappearance = {growth: 1.5, solo_min_m: 15, solo_mode_m: 25, solo_max_m: 35}`, `pacing.lead_time_s = 45.0`, `model.retry_temps = [0.45, 0.60, 0.75, 0.85]`.
- `language.py` -- Wraps `../../talezo/evaluation/validator.py` and `audit_suite.py`:
  - Multi-sentence splitting on `.` (validates each sentence independently).
  - Path 1 Living Spoken Talezo mode (`spoken_mode=True`): accepts and logs `shi;` mid-turn clause linking, `wochu-` (`wochuko`/`wochuki`/etc.), and phonotactically legal CV blends in `drift`, while hard-rejecting illegal consonant clusters (e.g., `glasheyeri`), dropped-vowel typos (`henozpa`), 3rd-person self-narration (`<speaker>ga`), self-quoting, truncated turns, and >80% token-overlap echoes.
  - Direct Talezo IPA G2P (`phonemes()`) and deterministic evidential shifts (`as_heard`, `as_own_memory`).
- `memory.py` -- Deterministic Talezo memory compaction (`compact()`), pinning the best memory of every sculpture (present or departed) under `on_stall = "keep_memory"`, gentle absence recall after `notice_absence_s`, `load_peer_primers()`, and `build_prompt()` with a 1st-person peer-directed Turn 0 opener.
- `arbiter.py` -- 1-token base-model logit routing (`reading_prompt`), weighted speaker selection (`next_speaker`), exponential disappearance scheduler (`schedule_departures`), True Cut-Off interruption (`cut_off`), and off-turn compaction trigger.
- `logbook.py` -- Hash-chained JSONL `Logbook`, deterministic `SessionState` fold, and invariant auditor `audit_logbook()`.
- `profiler.py` -- Lightweight `HardwareProfiler` measuring GPU VRAM (`torch.cuda` / `nvidia-smi`), System RAM RSS, `prompt_ms`, `decode_ms`, `tokens_per_sec`, `arbiter_ms`, `tts_ms`, `lead_buffer_s`, and `rtx_4060ti_16gb_fit`.
- `model_client.py` -- Backends for `LlamaServerClient` (HTTP + LoRA hot-swapping + 1-token logprobs), `HuggingFacePEFTClient` (local `Talezo-9B-BF16` + 6 `Personality-LoRAs` for Colab L4/A100), and `MockModel` for offline tests.
- `voice.py` -- `SilentVoice`, `KokoroVoice` (Kokoro ONNX + 20 ms True Cut-Off fade), `MultiChannelSpeakerOutput` (`sounddevice`), and RF64/WAV multitrack stem export.
- `session.py` -- `Session` runner with producer/consumer `lead_time_s` buffer, crash recovery (`reconcile()`), upward retry temperature ramp, profiler hooks, and `run_accelerated()` for fast 6-hour simulations.
- `archive.py` -- Post-day **context-aware interpretative translator** passing a 6-turn rolling conversation window plus Talezo difrasismo and root glossaries to the translator backend, with JSONL and HTML export.
- `test_runtime.py` -- Stdlib `unittest` suite verifying all runtime invariants without a GPU.

## Quick Usage

Run the unit test suite (pure Python stdlib, no GPU required):

```bash
python3 installation/runtime/test_runtime.py
```

Run an accelerated offline simulation in Python:

```python
from installation.runtime import (
    DEFAULT_CONFIG,
    MockModel,
    Session,
    SilentVoice,
    SimulatedClock,
    audit_logbook,
    make_config,
)

cfg = make_config(duration_h=0.25, seed=42)
model = MockModel(["biletiga demapa chularoko ka.", "biletiga mirapa chupozako ka."])
session = Session.open("runs/sim_01", cfg, {}, model, SilentVoice(), clock=SimulatedClock())
state, hw_report = session.run_accelerated(max_turns=20)
violations, counts, _ = audit_logbook("runs/sim_01/logbook.jsonl")
print(hw_report, violations)
```

## Future Direction: Dedicated Translator LoRA

`archive.py` currently relies on a 6-turn rolling window and dynamic difrasismo/root glossary prompted into the base model (or an external translator model). A natural future upgrade is training a dedicated **Translator LoRA** on Talezo-to-English/Spanish parallel literary pairs (preserving evidentials, difrasismos, and emergent spoken coinages like `wochu-` and `shi;`) so post-day archive generation runs fully offline on the gallery machine with higher literary fidelity and lower latency.
