#!/usr/bin/env python3
"""Minimal 6-Sculpture Talezo Runtime (Reference Implementation for Workstream B).

Runs all 6 sculptures on a single loaded Talezo-9B-BF16 base model (4-bit or 8-bit)
by hot-swapping the 6 thin (r=16) Personality-LoRAs via PEFT `set_adapter()` (<1 ms).

Implements the verified Talezo-9B runtime contract (ADR 0002, ADR 0009, ADR 0010):
- Strict 4-line Talezo state prompt (`Speaker / Listener / Context / Memory`).
- `enable_thinking=False` and `TEXT_TOKENIZER` unwrap for Qwen3.5 compatibility.
- Loads `peer_primers.json` (Personal Diaries) into each sculpture's private `Memory:` block.
- Pre-commit `<2 ms` grammar + cross-speaker anti-echo gate (up to 4 retries) before
  committing any turn to shared `Context:` (prevents Pitfall 4 contagion).
- Path 1 Spoken Talezo mode: supports multi-sentence turns (validating each sentence).
- Clean extension hooks for Workstream B: Arbiter turn selection, True Cut-Off
  interruptions, off-turn Compaction, progressive Disappearance, and 6-channel TTS.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "talezo" / "evaluation"))
import validator  # noqa: E402


SYSTEM_PROMPT = (
    "Respond with one natural grammatical Talezo v1.0 turn. "
    "Speak in 1st person (bileti) to your listener (lufopi). "
    "Never narrate yourself in 3rd person."
)


def validate_spoken_turn(
    text: str,
    speaker_handle: str,
    recent_turns: list[dict[str, Any]],
    allow_shi_linker: bool = False,
) -> tuple[bool, list[str]]:
    """Pre-commit runtime gate (<2 ms): grammar + anti-echo + 1st-person guard."""
    reasons: list[str] = []
    clean = text.strip()
    if not clean:
        return False, ["empty"]

    # Reject verbatim echo of any of the last 4 turns in shared Context
    recent_texts = {t["text"].strip() for t in recent_turns[-4:]}
    if clean in recent_texts:
        reasons.append("verbatim_echo")

    # Reject 3rd-person self-narration at start of utterance (e.g. "miraga ...")
    if re.match(rf"^{re.escape(speaker_handle)}(ga|pa|de|ni)\b", clean):
        reasons.append("third_person_self")

    # Path 1 Spoken Mode: split multi-sentence turns on '.' and validate each sentence
    sentences = [s.strip() + "." for s in clean.split(".") if s.strip()]
    if not sentences:
        return False, ["no_sentences"]

    for sent in sentences:
        res = validator.validate_utterance(sent)
        if not res["ok"]:
            reason = str(res.get("reason", "grammar_fail"))
            if allow_shi_linker and reason == "bad_clause_linker:shi":
                continue
            reasons.append(reason)

    return len(reasons) == 0, reasons


class SixSculptureRuntime:
    """Single-base, 6-LoRA local runtime for Talking Sculptures."""

    def __init__(
        self,
        base_model_dir: Path,
        plora_dir: Path,
        quant: str = "4bit",
        allow_shi_linker: bool = False,
        seed: int = 42,
    ) -> None:
        self.base_model_dir = Path(base_model_dir)
        self.plora_dir = Path(plora_dir)
        self.allow_shi_linker = allow_shi_linker
        self.rng = random.Random(seed)

        seeds_data = json.loads((self.plora_dir / "personality_seeds.json").read_text(encoding="utf-8"))
        self.sculptures = {s["sculpture_id"]: s for s in seeds_data["sculptures"]}
        self.handles = {s["sculpture_id"]: s["handle"] for s in seeds_data["sculptures"]}
        self.sids = list(self.sculptures.keys())

        primers_path = self.plora_dir / "peer_primers.json"
        self.peer_primers = (
            json.loads(primers_path.read_text(encoding="utf-8"))
            if primers_path.exists()
            else {}
        )

        # Load Talezo-9B-BF16 once (4-bit NF4 or 8-bit)
        bnb_cfg = (
            BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_use_double_quant=True,
            )
            if quant == "4bit"
            else BitsAndBytesConfig(load_in_8bit=True)
        )

        self.tokenizer = AutoTokenizer.from_pretrained(str(self.base_model_dir))
        self.text_tokenizer = getattr(self.tokenizer, "tokenizer", self.tokenizer)
        self.eos_id = self.text_tokenizer.eos_token_id

        try:
            self.text_tokenizer.apply_chat_template(
                [{"role": "user", "content": "hi"}],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            self.has_think = True
        except TypeError:
            self.has_think = False

        base = AutoModelForCausalLM.from_pretrained(
            str(self.base_model_dir),
            quantization_config=bnb_cfg,
            device_map="auto",
        )

        # Attach all 6 Personality LoRAs for <1 ms hot-swapping
        first_sid = self.sids[0]
        self.model = PeftModel.from_pretrained(
            base,
            str(self.plora_dir / first_sid / "final_adapter"),
            adapter_name=first_sid,
        )
        for sid in self.sids[1:]:
            self.model.load_adapter(
                str(self.plora_dir / sid / "final_adapter"),
                adapter_name=sid,
            )
        self.model.eval()

    def build_memory_block(self, speaker_sid: str, listener_sid: str) -> str:
        """Return the speaker's private Talezo diary impression of the listener (ADR 0010)."""
        impr = self.peer_primers.get(speaker_sid, {}).get("impressions", {}).get(listener_sid)
        if impr and impr.get("diary_talezo"):
            return impr["diary_talezo"]
        return f"biletiga {self.handles[listener_sid]}pa gowibapa chularoko ka."

    def format_prompt(
        self,
        speaker_sid: str,
        listener_sid: str,
        shared_turns: list[dict[str, Any]],
    ) -> str:
        speaker_h = self.handles[speaker_sid]
        listener_h = self.handles[listener_sid]
        recent = (
            " | ".join(f"{t['speaker']}: {t['text']}" for t in shared_turns[-6:])
            if shared_turns
            else f"vozufi {speaker_h}ga {listener_h}ni sahovude chegepoko ka."
        )
        memory_txt = self.build_memory_block(speaker_sid, listener_sid)
        last_line = (
            f"Partner ({shared_turns[-1]['speaker']}): {shared_turns[-1]['text']}"
            if shared_turns
            else f"Begin speaking to {listener_h} in Talezo v1.0."
        )
        user_txt = (
            f"Speaker: {speaker_h} | Listener: {listener_h}\n"
            f"Context: {recent}\n"
            f"Memory: {memory_txt}\n"
            f"{last_line}"
        )
        msgs = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_txt},
        ]
        kw: dict[str, Any] = {"tokenize": False, "add_generation_prompt": True}
        if self.has_think:
            kw["enable_thinking"] = False
        return self.text_tokenizer.apply_chat_template(msgs, **kw)

    def generate_gated_turn(
        self,
        speaker_sid: str,
        listener_sid: str,
        shared_turns: list[dict[str, Any]],
        max_retries: int = 4,
        max_new_tokens: int = 120,
    ) -> dict[str, Any]:
        """Generate a turn and gate it BEFORE committing to shared Context (Pitfall 4)."""
        self.model.set_adapter(speaker_sid)
        prompt = self.format_prompt(speaker_sid, listener_sid, shared_turns)
        inputs = self.text_tokenizer([prompt], return_tensors="pt").to(self.model.device)
        temps = [0.45, 0.35, 0.25, 0.20]

        best_text = ""
        best_reasons: list[str] = []
        for attempt in range(max_retries):
            temp = temps[min(attempt, len(temps) - 1)]
            with torch.no_grad():
                out = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=True,
                    temperature=temp,
                    top_p=0.92,
                    pad_token_id=self.eos_id,
                )
            gen_ids = out[0][inputs["input_ids"].shape[1] :]
            candidate = self.text_tokenizer.decode(gen_ids, skip_special_tokens=True).strip()
            ok, reasons = validate_spoken_turn(
                candidate,
                self.handles[speaker_sid],
                shared_turns,
                allow_shi_linker=self.allow_shi_linker,
            )
            best_text, best_reasons = candidate, reasons
            if ok:
                return {
                    "sculpture_id": speaker_sid,
                    "speaker": self.handles[speaker_sid],
                    "listener": self.handles[listener_sid],
                    "text": candidate,
                    "gate_pass": True,
                    "attempts": attempt + 1,
                    "reasons": [],
                }

        return {
            "sculpture_id": speaker_sid,
            "speaker": self.handles[speaker_sid],
            "listener": self.handles[listener_sid],
            "text": best_text,
            "gate_pass": False,
            "attempts": max_retries,
            "reasons": best_reasons,
        }

    def select_next_speaker(
        self,
        active_sids: list[str],
        last_sid: str | None,
    ) -> tuple[str, str]:
        """Placeholder turn-selector. Replace with Workstream B Arbiter (ADR 0004)."""
        candidates = [s for s in active_sids if s != last_sid] or active_sids
        speaker = self.rng.choice(candidates)
        listeners = [s for s in active_sids if s != speaker] or active_sids
        listener = last_sid if (last_sid and last_sid in listeners) else self.rng.choice(listeners)
        return speaker, listener

    def run_session(self, n_turns: int = 12, out_jsonl: Path | None = None) -> list[dict[str, Any]]:
        active_sids = list(self.sids)  # Hook: remove disappeared sculptures here (ADR 0005)
        shared_turns: list[dict[str, Any]] = []
        last_sid: str | None = None

        for turn_idx in range(1, n_turns + 1):
            speaker_sid, listener_sid = self.select_next_speaker(active_sids, last_sid)
            turn = self.generate_gated_turn(speaker_sid, listener_sid, shared_turns)
            turn["turn"] = turn_idx
            # Only commit gate-passing turns to shared Context to prevent contagion
            if turn["gate_pass"] or not shared_turns:
                shared_turns.append(turn)
            last_sid = speaker_sid

            status = "PASS" if turn["gate_pass"] else f"WARN({','.join(turn['reasons'])})"
            print(f"[T{turn_idx:02d}] {turn['speaker']} -> {turn['listener']} ({status}, try {turn['attempts']}): {turn['text']}")

            if out_jsonl:
                with open(out_jsonl, "a", encoding="utf-8") as f:
                    f.write(json.dumps(turn, ensure_ascii=False) + "\n")

        return shared_turns


def main() -> None:
    parser = argparse.ArgumentParser(description="Run minimal 6-sculpture Talezo loop.")
    parser.add_argument("--base-model", type=Path, required=True, help="Path to Talezo-9B-BF16/")
    parser.add_argument("--plora-dir", type=Path, required=True, help="Path to Personality-LoRAs/")
    parser.add_argument("--quant", choices=["4bit", "8bit"], default="4bit")
    parser.add_argument("--turns", type=int, default=12)
    parser.add_argument("--allow-shi-linker", action="store_true", help="Enable Path 1 spoken shi; linker mode")
    parser.add_argument("--out", type=Path, default=None, help="Optional output JSONL transcript path")
    args = parser.parse_args()

    rt = SixSculptureRuntime(
        base_model_dir=args.base_model,
        plora_dir=args.plora_dir,
        quant=args.quant,
        allow_shi_linker=args.allow_shi_linker,
    )
    rt.run_session(n_turns=args.turns, out_jsonl=args.out)


if __name__ == "__main__":
    main()
