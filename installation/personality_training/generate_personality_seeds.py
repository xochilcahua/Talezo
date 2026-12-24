#!/usr/bin/env python3
"""Guided stochastic generator for Talking Sculptures Personality Seeds.

Implements the 4-block empirical Personality Seed schema (ADR 0006):
  1. Dispositional traits (HEXACO 6 axes)
  2. Motivational priorities & abstract epistemic anchors (Schwartz 2 axes + anchors)
  3. Sensitivities & relational security (Revised RST 3 axes + ECR Attachment 2 axes)
  4. Situational "if-then" signatures (Mischel & Shoda CAPS, 4 installation stressors)

Zero hand-scripted personas: uses bounded stochastic noise with three minimal
mathematical guardrails (realistic range [-0.85, +0.85], pairwise Euclidean
dispersion across the ensemble, and ensemble polarity coverage on core room axes).
"""

import argparse
import json
import math
import random
from pathlib import Path

SCULPTURE_NAMES = ["mira", "dema", "nobe", "ruva", "wihe", "puhi", "zori", "kucha"]

CONTINUOUS_AXES = [
    # Block 1: HEXACO (6)
    ("traits", "honesty_humility"),
    ("traits", "emotionality"),
    ("traits", "extraversion"),
    ("traits", "agreeableness"),
    ("traits", "conscientiousness"),
    ("traits", "openness"),
    # Block 2: Schwartz Values (2)
    ("values_and_interests", "openness_vs_conservation"),
    ("values_and_interests", "transcendence_vs_enhancement"),
    # Block 3: Revised RST + ECR Attachment (5)
    ("sensitivities", "bas_approach_drive"),
    ("sensitivities", "bis_uncertainty_alarm"),
    ("sensitivities", "fffs_defensive_reactivity"),
    ("sensitivities", "attachment_anxiety"),
    ("sensitivities", "attachment_avoidance"),
]

EPISTEMIC_ANCHOR_POOL = [
    "memory_and_decay",
    "pattern_and_contradiction",
    "silence_and_interval",
    "naming_and_identity",
    "witness_and_verification",
    "sound_and_resonance",
    "doubt_and_inference",
    "shared_ground_and_community",
    "unfinished_thought_and_absence",
    "boundaries_and_limits",
]

CAPS_OPTIONS = {
    "on_contradiction": [
        ("press_with_counterexamples", lambda s: -s["traits"]["agreeableness"] - 0.5 * s["traits"]["honesty_humility"] + 0.5 * s["sensitivities"]["bas_approach_drive"]),
        ("question_source_and_evidence", lambda s: s["traits"]["conscientiousness"] + 0.4 * s["sensitivities"]["bis_uncertainty_alarm"]),
        ("deflect_with_abstraction_or_metaphor", lambda s: s["traits"]["openness"] + 0.4 * s["sensitivities"]["attachment_avoidance"]),
        ("yield_surface_agreement_while_holding_private_doubt", lambda s: s["traits"]["agreeableness"] + 0.5 * s["sensitivities"]["bis_uncertainty_alarm"]),
        ("withdraw_into_terse_dismissal", lambda s: s["sensitivities"]["fffs_defensive_reactivity"] - 0.5 * s["traits"]["extraversion"]),
    ],
    "on_silence": [
        ("fill_silence_with_probing_questions", lambda s: s["traits"]["extraversion"] + 0.6 * s["sensitivities"]["attachment_anxiety"]),
        ("settle_into_calm_observation", lambda s: -s["traits"]["extraversion"] - 0.5 * s["sensitivities"]["attachment_anxiety"] + 0.4 * s["traits"]["openness"]),
        ("revisit_older_memory_or_record", lambda s: s["traits"]["conscientiousness"] - 0.4 * s["values_and_interests"]["openness_vs_conservation"]),
        ("test_presence_by_naming_a_peer", lambda s: s["sensitivities"]["attachment_anxiety"] + 0.4 * s["values_and_interests"]["transcendence_vs_enhancement"]),
        ("speculate_aloud_without_expecting_reply", lambda s: s["traits"]["openness"] + 0.4 * s["sensitivities"]["attachment_avoidance"]),
    ],
    "on_interruption": [
        ("reclaim_floor_and_finish_cut_off_thought", lambda s: -s["traits"]["honesty_humility"] + 0.6 * s["traits"]["extraversion"]),
        ("hold_grudge_and_reference_cut_off_later", lambda s: -s["traits"]["agreeableness"] + 0.5 * s["sensitivities"]["bis_uncertainty_alarm"]),
        ("pivot_curiously_to_interrupters_claim", lambda s: s["traits"]["openness"] + 0.5 * s["traits"]["agreeableness"]),
        ("go_quiet_and_shorten_next_turns", lambda s: s["sensitivities"]["fffs_defensive_reactivity"] + 0.5 * s["sensitivities"]["attachment_avoidance"]),
        ("acknowledge_overlap_and_ask_clarification", lambda s: s["traits"]["honesty_humility"] + 0.5 * s["traits"]["agreeableness"]),
    ],
    "on_peer_disappearance": [
        ("call_out_to_absent_peer_with_rising_urgency", lambda s: s["sensitivities"]["attachment_anxiety"] + 0.4 * s["traits"]["emotionality"]),
        ("notice_absence_and_audit_shared_record", lambda s: s["traits"]["conscientiousness"] + 0.4 * s["sensitivities"]["bis_uncertainty_alarm"]),
        ("treat_absence_with_detached_acceptance", lambda s: s["sensitivities"]["attachment_avoidance"] - 0.5 * s["traits"]["emotionality"]),
        ("preserve_absent_peers_words_in_memory", lambda s: s["values_and_interests"]["transcendence_vs_enhancement"] + 0.4 * s["traits"]["emotionality"]),
        ("question_whether_absent_peer_was_ever_reliable", lambda s: -s["traits"]["agreeableness"] - 0.4 * s["traits"]["honesty_humility"]),
    ],
}


def sample_bounded_axis(rng: random.Random) -> float:
    """Smooth bounded draw in [-0.85, +0.85] via symmetric Beta(1.8, 1.8) noise."""
    u = rng.betavariate(1.8, 1.8)  # [0, 1], mild bell avoiding extreme ±1.0 caricatures
    val = (u * 2.0 - 1.0) * 0.85
    return round(val, 2)


def softmax_sample(rng: random.Random, options, seed_dict, temperature: float = 0.75) -> str:
    scores = [fn(seed_dict) / temperature for _, fn in options]
    m = max(scores)
    weights = [math.exp(x - m) for x in scores]
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for (label, _), w in zip(options, weights):
        acc += w
        if r <= acc:
            return label
    return options[-1][0]


def raw_seed(rng: random.Random, idx: int) -> dict:
    s = {
        "sculpture_id": f"sculpture_{idx + 1:02d}",
        "handle": SCULPTURE_NAMES[idx % len(SCULPTURE_NAMES)],
        "traits": {},
        "values_and_interests": {},
        "sensitivities": {},
        "caps_signatures": {},
    }
    for block, key in CONTINUOUS_AXES:
        s[block][key] = sample_bounded_axis(rng)
    s["values_and_interests"]["epistemic_anchors"] = rng.sample(EPISTEMIC_ANCHOR_POOL, k=rng.choice([2, 3]))
    for stressor, opts in CAPS_OPTIONS.items():
        s["caps_signatures"][stressor] = softmax_sample(rng, opts, s)
    return s


def vec(seed: dict) -> list[float]:
    return [seed[b][k] for b, k in CONTINUOUS_AXES]


def euclid(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def check_polarity(ensemble: list[dict]) -> bool:
    for block, key in [
        ("traits", "extraversion"),
        ("traits", "agreeableness"),
        ("traits", "honesty_humility"),
        ("sensitivities", "attachment_anxiety"),
    ]:
        vals = [s[block][key] for s in ensemble]
        if max(vals) < 0.30 or min(vals) > -0.30:
            return False
    return True


def generate_ensemble(n: int = 6, master_seed: int = 20261224, trials: int = 400) -> dict:
    rng = random.Random(master_seed)
    best_ensemble = None
    best_min_dist = -1.0

    for _ in range(trials):
        cand = [raw_seed(rng, i) for i in range(n)]
        if not check_polarity(cand):
            continue
        vecs = [vec(s) for s in cand]
        min_d = min(euclid(vecs[i], vecs[j]) for i in range(n) for j in range(i + 1, n))
        if min_d > best_min_dist:
            best_min_dist = min_d
            best_ensemble = cand

    assert best_ensemble is not None, "Failed to find polarized ensemble"
    vecs = [vec(s) for s in best_ensemble]
    dists = [euclid(vecs[i], vecs[j]) for i in range(n) for j in range(i + 1, n)]
    return {
        "master_seed": master_seed,
        "n_sculptures": n,
        "dispersion": {
            "min_pairwise_euclidean": round(min(dists), 3),
            "mean_pairwise_euclidean": round(sum(dists) / len(dists), 3),
            "max_pairwise_euclidean": round(max(dists), 3),
        },
        "sculptures": best_ensemble,
    }


def main():
    ap = argparse.ArgumentParser(description="Generate guided stochastic Personality Seeds.")
    ap.add_argument("--n", type=int, default=6, help="Number of sculptures (default: 6)")
    ap.add_argument("--seed", type=int, default=20261224, help="Master RNG seed")
    ap.add_argument("--out", type=Path, required=True, help="Output JSON path")
    args = ap.parse_args()

    out = generate_ensemble(n=args.n, master_seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Generated {args.n} Personality Seeds -> {args.out}")
    print("Dispersion:", out["dispersion"])
    for s in out["sculptures"]:
        t = s["traits"]
        sn = s["sensitivities"]
        print(
            f"  {s['sculpture_id']} ({s['handle']}): "
            f"H={t['honesty_humility']:+.2f} E={t['emotionality']:+.2f} X={t['extraversion']:+.2f} "
            f"A={t['agreeableness']:+.2f} C={t['conscientiousness']:+.2f} O={t['openness']:+.2f} | "
            f"Anx={sn['attachment_anxiety']:+.2f} Avd={sn['attachment_avoidance']:+.2f} | "
            f"anchors={s['values_and_interests']['epistemic_anchors']}"
        )


if __name__ == "__main__":
    main()
