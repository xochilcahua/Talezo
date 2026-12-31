"""Arbiter: speaker selection, 1-token logit routing, pacing, disappearance schedule, and True Cut-Off."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

from . import language
from .config import config_hash

REPETITION_WINDOW = 8   # Turns inspected to measure topic novelty
STALL_FAILURES = 2      # Consecutive failed sculptures before triggering a topic reset
TIE_MARGIN = 0.02       # Relative weight margin considered a tie
MIN_PROB_MASS = 0.05    # Below this total probability mass, ignore base-model reading
ABSTAIN_TOKEN = "abstain"

EVENTS_PROMPT = (
    "You give the floor in a room of several speakers. You get facts about who spoke to whom, "
    f'not their words. Reply only with the name of who should speak next, or "{ABSTAIN_TOKEN}" '
    "if the facts favour nobody."
)
DIALOGUE_PROMPT = (
    "You read a conversation in {} among several speakers. Each line is \"name: words\". "
    "Reply only with the name of who speaks next."
)


def seeded_rng(state: Any, *tags: Any) -> random.Random:
    """Deterministic per-decision RNG so resumed sessions make identical choices."""
    digest = config_hash([state.seed, *tags])[:16]
    return random.Random(int(digest, 16))


def schedule_departures(config: dict[str, Any], seed: int) -> dict[str, float]:
    """Schedule when each sculpture disappears (seconds). The last sculpture stays until closing."""
    rng = random.Random(int(config_hash([seed, "departures"])[:16], 16))
    duration_s = config["duration_h"] * 3600.0
    disp = config["disappearance"]
    solo_s = 60.0 * rng.triangular(disp["solo_min_m"], disp["solo_max_m"], disp["solo_mode_m"])
    cutoff_s = duration_s - solo_s * min(1.0, duration_s / (6.0 * 3600.0))
    growth = disp["growth"]

    def _sample_time(u: float) -> float:
        return u if growth == 0 else math.log1p(u * math.expm1(growth)) / growth

    names = [fig["name"] for fig in config["sculptures"]]
    rng.shuffle(names)
    times = sorted(_sample_time(rng.random()) * cutoff_s for _ in names[2:]) + [cutoff_s]
    return dict(zip(names, (round(t, 3) for t in times)))


def _present_figures(state: Any) -> dict[str, dict[str, Any]]:
    return {f["name"]: f for f in state.config["sculptures"] if f["name"] in state.present}


def pause_duration(state: Any) -> float:
    """Silence before the next turn: seconds with six voices, minutes with one."""
    pacing = state.config["pacing"]
    if state.floor_taker:
        return 0.0
    total = len(state.config["sculptures"])
    remaining = len(state.present)
    median = pacing["pause_s"] * (total / remaining) ** pacing["solitude_exponent"]
    rng = seeded_rng(state, "pause", state.turn_index)
    sample = rng.lognormvariate(math.log(median), pacing["dispersion"])
    return round(min(pacing["pause_max_s"], sample), 3)


def is_repeating(state: Any) -> bool:
    """Return True if recent turns in the current thread mostly repeat earlier ideas."""
    if len(state.turns) - state.thread_start < REPETITION_WINDOW:
        return False
    texts = [turn["text"] for turn in state.turns]
    score = language.novelty(
        texts[-REPETITION_WINDOW:],
        texts[:-REPETITION_WINDOW],
        list(state.memory),
    )
    return score < state.config["pacing"]["novelty_threshold"]


def check_stall(state: Any, t: float) -> str | None:
    """Detect whether the current thread stalled ('new_topic'), paused long ('memory'), or is live (None)."""
    if len(state.turns) == state.thread_start or state.floor_taker:
        return None
    if is_repeating(state) or sum(state.stalled.values()) >= STALL_FAILURES:
        return "new_topic"
    last_turn = state.turns[-1]
    silence_s = t - last_turn["t"] - last_turn["duration"]
    if silence_s >= state.config["memory"]["notice_silence_s"]:
        return "memory"
    return None


def relation_stance(state: Any, speaker: str, other: str) -> float:
    """Extract speaker's diary stance toward `other` in [-1.0, 1.0]."""
    for entry in state.memory[speaker]["diary"]:
        if entry.get("about") == other:
            return language.stance(entry["text"], other)
    return 0.0


def _arbiter_weight(state: Any, key: str) -> float:
    return float(state.config.get("arbiter", {}).get(key, 0.0))


def needs_reading(state: Any) -> bool:
    """Return True if the base model should perform a 1-token logit reading of the room."""
    if (
        not _arbiter_weight(state, "context_weight")
        or not state.turns
        or state.floor_taker
        or len(state.present) < 2
    ):
        return False
    if not state.reading:
        return True
    return [state.reading["heard_count"], state.reading["present"]] != [len(state.turns), state.present]


def candidates_state(state: Any) -> dict[str, dict[str, Any]]:
    """Deterministic eligibility and conversational obligations for every sculpture."""
    last_turn = state.turns[-1] if state.turns else None
    facts: dict[str, dict[str, Any]] = {}
    for name in state.memory:
        if name not in state.present:
            facts[name] = {"eligible": False, "reason": "absent"}
            continue
        own_indices = [i for i, turn in enumerate(state.turns) if turn["sculpture"] == name]
        last_idx = own_indices[-1] if own_indices else -1
        addressed_by = [
            turn
            for turn in state.turns[max(last_idx + 1, state.thread_start):]
            if turn["target"] == name
        ]
        facts[name] = {
            "eligible": True,
            "turns_silent": len(state.turns) - 1 - last_idx if own_indices else None,
            "addressed_by": addressed_by[-1]["sculpture"] if addressed_by else None,
            "asked_question": any(language.is_question(t["text"]) for t in addressed_by),
            "was_cut_off": bool(state.memory[name]["unspoken"]),
            "just_spoke": bool(last_turn and last_turn["sculpture"] == name),
            "stalled_count": state.stalled.get(name, 0),
        }
    return facts


def _events_summary(state: Any, start: int, speaking_now: tuple[str, str] | None = None) -> str:
    def _describe_turn(who: str, target: str, text: str, cut_by: str | None) -> str:
        line = f"{who} spoke to {target or 'nobody in particular'}"
        if language.is_question(text):
            line += " and asked a question"
        others = [n for n in state.memory if n not in (who, target) and language.mentions(text, n)]
        if others:
            line += f"; mentioned {', '.join(others)}"
        if cut_by:
            line += f"; cut off by {cut_by}"
        return line

    lines = [
        _describe_turn(t["sculpture"], t["target"], t["text"], t.get("cut_off_by"))
        for t in state.turns[start:]
    ]
    if speaking_now:
        who, text = speaking_now
        target = language.addressee(text, active_listener(state, who), set(state.memory) - {who})
        lines.append(_describe_turn(who, target, text, None) + "; still speaking")

    facts = candidates_state(state)
    names = [n for n in state.present if not (speaking_now and n == speaking_now[0])]
    seeded_rng(state, "list_order", len(state.turns)).shuffle(names)

    def _describe_candidate(name: str) -> str:
        h = facts[name]
        parts = [
            "has not spoken yet"
            if h["turns_silent"] is None
            else "has just spoken"
            if h["just_spoke"]
            else f"last spoke {h['turns_silent']} turns ago"
        ]
        if h["addressed_by"]:
            verb = "asked" if h["asked_question"] else "spoke to"
            parts.append(f"{h['addressed_by']} {verb} {name} and got no answer yet")
        if h["was_cut_off"]:
            parts.append("was cut off and has something left to say")
        return f"- {name}: {'; '.join(parts)}"

    return "\n".join(["Events, oldest first:", *(lines or ["none"]), "", "Present:", *map(_describe_candidate, names)])


def reading_prompt(state: Any, speaking_now: tuple[str, str] | None = None) -> list[dict[str, str]]:
    """Build the arbiter's 1-token routing prompt from public room history only (no private diaries)."""
    start = state.thread_start + max(0, (len(state.turns) - state.thread_start - 12) // 12 * 12)
    if state.config["arbiter"]["reading_mode"] == "events":
        return [
            {"role": "system", "content": EVENTS_PROMPT},
            {"role": "user", "content": _events_summary(state, start, speaking_now)},
        ]
    transcript = "\n".join(
        f"{t['sculpture']}: {t['text']}{' ...' if t.get('cut_off_by') else ''}"
        for t in state.turns[start:]
    )
    if speaking_now:
        transcript += f"\n{speaking_now[0]}: {speaking_now[1]} ..."
    names = list(state.present)
    seeded_rng(state, "list_order", len(state.turns)).shuffle(names)
    return [
        {"role": "system", "content": DIALOGUE_PROMPT.format(language.LANGUAGE_NAME)},
        {"role": "user", "content": f"{transcript}\n\nPresent: {', '.join(names)}"},
    ]


def is_uncertain(state: Any, masses: dict[str, float]) -> str | None:
    """Return a reason string if logit masses are too weak/flat to trust, else None."""
    total = sum(masses.values())
    if total < MIN_PROB_MASS:
        return "did_not_name_speaker"
    if max(masses.values()) < state.config["arbiter"]["min_confidence"]:
        return "below_min_confidence"
    return None


def next_speaker(state: Any) -> tuple[str, bool, dict[str, Any]]:
    """Offer the floor to a present sculpture. Returns (name, stays_silent, decision_info)."""
    figures = _present_figures(state)
    if state.floor_taker in figures:
        return state.floor_taker, False, {"reason": "interrupt"}

    rng = seeded_rng(state, "turn", state.turn_index)
    last_turn = state.turns[-1] if state.turns else None
    repeating = is_repeating(state)
    reading = (
        state.reading
        if state.reading and state.reading["heard_count"] == len(state.turns)
        else None
    )
    masses = {n: reading["masses"].get(n, 0.0) for n in figures} if reading and reading.get("masses") else {}
    abstained = is_uncertain(state, masses) if _arbiter_weight(state, "context_weight") and reading else None
    ctx_weight = 0.0 if abstained or not masses else _arbiter_weight(state, "context_weight")

    weights: dict[str, float] = {}
    factors_by_name: dict[str, dict[str, float]] = {}
    for name, fig in figures.items():
        wait = state.turn_index - state.offers[name]
        factors = factors_by_name[name] = {
            "initiative": 0.25 + fig["initiative"],
            "wait": 1.0 + wait / len(figures),
        }
        if last_turn:
            if ctx_weight:
                factors["reading"] = 1.0 - ctx_weight + ctx_weight * len(figures) * masses[name] / sum(masses.values())
                if state.config.get("arbiter", {}).get("always_boost_addressed", True) and last_turn["target"] == name:
                    factors["addressed"] = 2.0
            elif last_turn["target"] == name:
                factors["addressed"] = 3.0
            if last_turn["sculpture"] != name:
                factors["relation"] = 1.0 + _arbiter_weight(state, "relation_weight") * abs(
                    relation_stance(state, name, last_turn["sculpture"])
                )
            if last_turn["sculpture"] == name and len(figures) > 1:
                factors["just_spoke"] = 0.1
            if repeating and name != last_turn["sculpture"]:
                last_agree = next(
                    f["agreeableness"] for f in state.config["sculptures"] if f["name"] == last_turn["sculpture"]
                )
                contrast = abs(fig["agreeableness"] - last_agree)
                factors["contrast"] = (1.0 + contrast) * (1.0 + wait / len(figures))
        if state.stalled.get(name):
            factors["stalled"] = 0.1 ** state.stalled[name]
        weights[name] = math.prod(factors.values())

    chosen = rng.choices(list(weights), weights=list(weights.values()))[0]
    was_addressed = last_turn is not None and last_turn["target"] == chosen
    silence_prob = 0.0 if was_addressed else 0.3 * (1.0 - figures[chosen]["initiative"])
    total_w, max_w = sum(weights.values()), max(weights.values())
    tied = [n for n, w in weights.items() if w >= max_w * (1.0 - TIE_MARGIN)]

    return chosen, rng.random() < silence_prob, {
        "reason": "context" if ctx_weight else "structure",
        "repeating": repeating,
        "weights": {n: round(w / total_w, 4) for n, w in weights.items()},
        "factors": {n: {k: round(v, 3) for k, v in f.items() if v != 1} for n, f in factors_by_name.items()},
        "tie": tied if len(tied) > 1 else [],
        "abstained": abstained,
        "ineligible": {n: h["reason"] for n, h in candidates_state(state).items() if not h["eligible"]},
    }


def default_listener(state: Any, name: str) -> str:
    """Pick a peer to address when nobody is waiting for a reply."""
    for idx in reversed(state.memory[name]["heard"]):
        if state.turns[idx]["sculpture"] != name:
            return state.turns[idx]["sculpture"]
    peers = [n for n in state.present if n != name] or [n for n in state.memory if n != name]
    return seeded_rng(state, "listener", state.turn_index).choice(peers)


def active_listener(state: Any, name: str) -> str:
    """Resolve who 'lufopi' (you) refers to: whoever addressed `name` last, or the last speaker."""
    window = state.turns[state.thread_start:]
    for turn in reversed(window[-6:]):
        if turn["sculpture"] == name:
            break
        if turn["target"] == name:
            return turn["sculpture"]
    return next((t["sculpture"] for t in window[-1:] if t["sculpture"] != name), "")


def cut_off(
    state: Any,
    speaker: str,
    text: str,
    read_fn: Callable[[list[dict[str, str]], list[str]], dict[str, float] | None] = lambda prompt, names: None,
) -> tuple[int, str] | None:
    """True Cut-Off interruption: returns (spoken_word_count, interrupter_name) or None."""
    words = text.split()
    figures = _present_figures(state)
    figures.pop(speaker, None)
    if len(words) < 6 or not figures:
        return None
    rng = seeded_rng(state, "cut_off", state.turn_index)
    prob = state.config["pacing"]["interrupt_prob"] * (3.0 if is_repeating(state) else 1.0)
    if rng.random() >= prob:
        return None

    weights = [
        (0.1 + f["initiative"])
        * (1.1 - f["agreeableness"])
        * (1.0 + _arbiter_weight(state, "relation_weight") * max(0.0, -relation_stance(state, name, speaker)))
        for name, f in figures.items()
    ]
    cut_at = rng.randint(max(3, int(0.4 * len(words))), int(0.8 * len(words)))
    ctx_weight = _arbiter_weight(state, "context_weight")
    masses = read_fn(reading_prompt(state, (speaker, " ".join(words[:cut_at]))), list(figures)) if ctx_weight else None
    if masses and not is_uncertain(state, masses):
        total = sum(masses.values())
        weights = [
            w * (1.0 - ctx_weight + ctx_weight * len(figures) * masses[n] / total)
            for n, w in zip(figures, weights)
        ]
    interrupter = rng.choices(list(figures), weights=weights)[0]
    return cut_at, interrupter


def who_to_compact(state: Any, next_name: str) -> str | None:
    """Return a present sculpture whose literal buffer exceeds recent_turns (off-turn when possible)."""
    limit = state.config["memory"]["recent_turns"]
    for name in state.present:
        mem = state.memory[name]
        if (name != next_name or len(state.present) == 1) and len(mem["heard"]) - mem["compacted"] > limit:
            return name
        if any(i < state.thread_start for i in mem["heard"][mem["compacted"]:]):
            return name
    return None
