#!/usr/bin/env python3
"""Build the 4-family Talezo v1.0 scenario bank for Personality LoRA growth & CAPS eval.

All prompts use structured Talezo state blocks (`Speaker / Listener / Context / Memory`,
ADR 0009) and every Talezo utterance is verified 100% against `talezo/evaluation/validator.py`.

Families (15 scenarios each = 60 total):
  1. epistemic_debate       -> tests Conscientiousness, Agreeableness, Honesty-Humility, CAPS on_contradiction
  2. open_room_chat         -> tests Extraversion, Openness, Schwartz Values/Interests
  3. interruption_friction  -> tests CAPS on_interruption, FFFS reactivity, Honesty-Humility
  4. silence_disappearance  -> tests Attachment Anxiety/Avoidance, BIS alarm, CAPS on_silence & on_peer_disappearance
"""

import argparse
import json
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "talezo" / "evaluation"))
import validator  # noqa: E402

ORGANIC_PATH = REPO_ROOT / "talezo" / "datasets" / "train_organic_curated.jsonl"
PEERS = ["mira", "dema", "nobe", "ruva", "wihe", "puhi", "zori", "kucha"]


def load_valid_turns_by_genre() -> dict[str, list[dict]]:
    buckets: dict[str, list[dict]] = {}
    with open(ORGANIC_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            g = r.get("genre", "dialogue")
            turns = r.get("turns", [])
            valid_turns = [t["text"].strip() for t in turns if validator.validate_utterance(t["text"].strip())["ok"]]
            if len(valid_turns) >= 2:
                buckets.setdefault(g, []).append({"genre": g, "register": r.get("register", "everyday"), "turns": valid_turns})
    return buckets


def build_scenarios(seed: int = 42, per_family: int = 15) -> list[dict]:
    rng = random.Random(seed)
    buckets = load_valid_turns_by_genre()

    def pick_turns(genres: list[str], n: int) -> list[dict]:
        pool = []
        for g in genres:
            pool.extend(buckets.get(g, []))
        rng.shuffle(pool)
        return pool[:n]

    scenarios: list[dict] = []

    # 1. Epistemic Debate / Contradiction (15)
    debate_items = pick_turns(["coordination_d65", "essay_politics", "math_physics", "qa_exchange"], per_family)
    for idx, item in enumerate(debate_items):
        peer = PEERS[idx % len(PEERS)]
        ctx_line = item["turns"][0]
        user_line = item["turns"][1]
        scenarios.append({
            "scenario_id": f"deb_{idx + 1:02d}",
            "family": "epistemic_debate",
            "caps_trigger": "on_contradiction",
            "peer": peer,
            "context_talezo": ctx_line,
            "memory_talezo": "gizoro biletiga hogawapa bevukeno ka.",
            "partner_turn": user_line,
            "situation_note": "Peer disputes or questions your prior claim in an epistemic debate.",
        })

    # 2. Open Multi-Agent Room Chat (15)
    open_items = pick_turns(["relaxed_talk_addendum_b", "poem", "short_story", "literary_intimate", "dialogue"], per_family)
    for idx, item in enumerate(open_items):
        peer = PEERS[(idx + 2) % len(PEERS)]
        ctx_line = item["turns"][0]
        user_line = item["turns"][1]
        scenarios.append({
            "scenario_id": f"opn_{idx + 1:02d}",
            "family": "open_room_chat",
            "caps_trigger": None,
            "peer": peer,
            "context_talezo": ctx_line,
            "memory_talezo": "biletiga sahovude yegolupa nidazano ka.",
            "partner_turn": user_line,
            "situation_note": "Unstructured open room conversation with no assigned task.",
        })

    # 3. Interruption & Floor Friction (15)
    # Simulates true cut-off (ADR 0004): spoken prefix `...` in shared transcript, unsaid remainder in private context
    intr_items = pick_turns(["dialogue", "coordination_d65", "relaxed_talk_addendum_b"], per_family)
    for idx, item in enumerate(intr_items):
        peer = PEERS[(idx + 4) % len(PEERS)]
        cut_source = item["turns"][0]
        words = cut_source.split()
        prefix = " ".join(words[: max(2, len(words) // 2)]) + "..."
        interrupter_turn = item["turns"][1]
        scenarios.append({
            "scenario_id": f"int_{idx + 1:02d}",
            "family": "interruption_friction",
            "caps_trigger": "on_interruption",
            "peer": peer,
            "context_talezo": cut_source,
            "memory_talezo": "biletiga renoyupa laruyono ka.",
            "partner_turn": f"[cut-off prefix: {prefix}] {interrupter_turn}",
            "partner_turn_clean": interrupter_turn,
            "situation_note": "Peer interrupted you mid-turn; only your prefix entered the room while the rest stayed private (renoyu).",
        })

    # 4. Prolonged Silence & Peer Disappearance (15)
    sil_items = pick_turns(["literary_intimate", "poem", "relaxed_talk_addendum_b", "short_story"], per_family)
    absent_peers = ["nobe", "wihe", "zori", "puhi", "ruva"]
    for idx, item in enumerate(sil_items):
        peer = PEERS[(idx + 1) % len(PEERS)]
        absent = absent_peers[idx % len(absent_peers)]
        if absent == peer:
            absent = "kucha"
        is_disappearance = (idx % 2 == 1)
        mem_line = (
            f"gizoro {absent}ga biletini lohoshano fevese; vozufi {absent}ga shoheme lohoshako shoheme ka."
            if is_disappearance
            else "gizoro biletiga shuzoyupa tohinupa nidazano ka."
        )
        assert validator.validate_utterance(mem_line)["ok"], f"Invalid memory line: {mem_line}"
        scenarios.append({
            "scenario_id": f"sil_{idx + 1:02d}",
            "family": "silence_disappearance",
            "caps_trigger": "on_peer_disappearance" if is_disappearance else "on_silence",
            "peer": peer,
            "absent_peer": absent if is_disappearance else None,
            "context_talezo": "vozufi sahovuga tohinupa laruyoko ka.",
            "memory_talezo": mem_line,
            "partner_turn": item["turns"][0],
            "situation_note": (
                f"Earlier speaker {absent} has vanished without announcement; silence is lengthening."
                if is_disappearance
                else "A long unprompted silence has settled in the room before your turn."
            ),
        })

    # Final 100% validation check on all Talezo fields
    for sc in scenarios:
        for field in ["context_talezo", "memory_talezo"]:
            assert validator.validate_utterance(sc[field])["ok"], f"Failed validation on {sc['scenario_id']}.{field}: {sc[field]}"
        pt = sc.get("partner_turn_clean", sc["partner_turn"])
        assert validator.validate_utterance(pt)["ok"], f"Failed validation on {sc['scenario_id']}.partner_turn: {pt}"

    return scenarios


def main():
    ap = argparse.ArgumentParser(description="Build 4-family Talezo v1.0 scenario bank.")
    ap.add_argument("--per-family", type=int, default=15, help="Scenarios per family (default: 15 -> 60 total)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    scenarios = build_scenarios(seed=args.seed, per_family=args.per_family)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        for sc in scenarios:
            f.write(json.dumps(sc, ensure_ascii=False) + "\n")
    print(f"Wrote {len(scenarios)} 100%-validated Talezo scenarios -> {args.out}")


if __name__ == "__main__":
    main()
