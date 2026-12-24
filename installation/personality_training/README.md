# Personality LoRA Growth Toolkit (`installation/personality_training/`)

Offline toolkit for growing per-**Sculpture** **Personality LoRAs** (`r=16`, native Talezo) on top of the frozen **`Talezo-9B`** base (ADR 0006, ADR 0009).

## Architecture (2-Round Hybrid Moderator Loop)
1. **Guided Stochastic Seed Generation (`generate_personality_seeds.py`):** Samples 6 (default) 4-block empirical **Personality Seeds** (HEXACO + Schwartz values/epistemic anchors + Revised RST & ECR Attachment + CAPS `"if-then"` triggers) with bounded noise (`[-0.85, +0.85]`), pairwise dispersion, and polarity coverage — zero hand-scripted characters.
2. **4-Family Talezo Scenario Bank (`build_scenario_bank.py`):** Generates 60 100%-validated Talezo scenarios across `epistemic_debate`, `open_room_chat`, `interruption_friction`, and `silence_disappearance` using structured `Speaker / Listener / Context / Memory` prompts.
3. **Part A Deterministic Scorer (`deterministic_moderator.py`):** Hard-gates every candidate on Talezo grammar, valency, genderless rules, and zero self-quoting, then scores continuous linguistic bands weighted by scenario family.
4. **Part B Semantic Judge (Offline Blind LLM):** Ranks surviving candidate sets across mini-conversations against each Sculpture's 4-block seed and produces **seed-contrastive** DPO pairs (contrasting Winners against both generic `Talezo-9B` and opposing Sculptures).
5. **2-Round Growth (`r=16`):** Stage 1 prompt-free SFT warmup (+ 25% Talezo replay) -> Stage 2 KL-anchored DPO -> Round 2 on-policy refinement -> 4-gate verification (blind attribution, CAPS vignettes, `<= 2%` Talezo grammar regression, cross-Sculpture divergence).

## Quick Local Verification
```bash
PYTHONDONTWRITEBYTECODE=1 python3 installation/personality_training/generate_personality_seeds.py --n 6 --out /tmp/seeds_test.json
PYTHONDONTWRITEBYTECODE=1 python3 installation/personality_training/build_scenario_bank.py --out /tmp/scenarios_test.jsonl
```
