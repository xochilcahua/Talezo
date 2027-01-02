"""Sculpture memory: personal diaries, deterministic compaction, absence recall, and prompt building."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import language

RECENT_SUPPRESS_TURNS = 24  # Turns during which a just-said idea is not yet recalled as memory
ACTIVE_TOPIC_TURNS = 2      # Recent turns inspected to determine who/what is currently in play
COMMON_ROOTS = frozenset({"bileti", "lufopi", "demaga", "gideshi", "lohosha"})
TOKENS_PER_WORD = 4         # Talezo averages ~4 BPE tokens per word; governs summary token budget
EMPTY_USER_TURN = ""


def visible_text(turn: dict[str, Any]) -> str:
    """What the room heard: a cut-off turn ends with an ellipsis."""
    return turn["text"] + (" ..." if turn.get("cut_off_by") else "")


def sanitize_diary_entry(speaker: str, about: str, text: str) -> str:
    """Deterministically normalize a diary entry into 1st-person memory (-no) Talezo."""
    out = text.strip()
    if not out:
        return out
    # 1. Rewrite 3rd-person self-reference (<speaker>ga/pa/ni/de -> bileti...)
    out = re.sub(rf"\b{re.escape(speaker)}({language.ROLE_PATTERN})\b", r"bileti\1", out)
    # 2. Replace stray lufopi in private diaries with <about>
    if about:
        out = re.sub(rf"\blufopi({language.ROLE_PATTERN})\b", rf"{about}\1", out)
        out = re.sub(r"\blufopi\b", about, out)
    # 3. Replace non-standard clause linkers shiwa; / shi; with fevese;
    out = re.sub(r"\b(?:shiwa|shi);", "fevese;", out)
    # 4. Shift present -ko verb endings to memory -no
    def _shift_ko(match: re.Match[str]) -> str:
        word = match.group(0)
        if word in language.LEXICON or len(word) <= 2 or not word.endswith("ko"):
            return word
        root = word[:-2]
        if root in language.LEXICON:
            return root + "no" if language.LEXICON[root]["type"] == "V" else word
        if language._is_legal_cv_coinage(word) == "V":
            return root + "no"
        return word

    return re.sub(r"[a-z]+", _shift_ko, out)


def sanitize_diaries(diaries: dict[str, list[dict[str, str]]]) -> dict[str, list[dict[str, str]]]:
    """Return a sanitized copy of all diary entries."""
    cleaned: dict[str, list[dict[str, str]]] = {}
    for speaker, entries in diaries.items():
        cleaned[speaker] = [
            {
                **entry,
                "text": sanitize_diary_entry(speaker, entry.get("about", ""), entry.get("text", "")),
            }
            for entry in entries
        ]
    return cleaned


def load_peer_primers(path: str | Path, *, sanitize: bool = False) -> dict[str, list[dict[str, str]]]:
    """Load and normalize peer_primers.json into {speaker: [{about, text}, ...]}.

    Accepts:
      - Release peer_primers.json: {sculpture_id: {"handle": name, "impressions": {peer_id: {"peer_handle": peer, "diary_talezo": "..."}}}}
      - {speaker: [{"about": peer, "text": "..."}, ...]}
      - {speaker: [{"sobre": peer, "texto": "..."}, ...]}
      - {speaker: {peer: "..."}}
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "diaries" in raw and isinstance(raw["diaries"], dict):
        raw = raw["diaries"]
    normalized: dict[str, list[dict[str, str]]] = {}
    for speaker, entries in raw.items():
        target_speaker = str(speaker)
        items: list[dict[str, str]] = []
        if isinstance(entries, dict) and "handle" in entries and isinstance(entries.get("impressions"), dict):
            target_speaker = str(entries["handle"]).strip()
            for peer_id, imp in entries["impressions"].items():
                if not isinstance(imp, dict):
                    continue
                about = imp.get("peer_handle") or imp.get("about") or str(peer_id)
                text = imp.get("diary_talezo") or imp.get("text") or ""
                if isinstance(text, str) and text.strip():
                    items.append({"about": str(about).strip(), "text": text.strip()})
        elif isinstance(entries, dict):
            for peer, text in entries.items():
                if isinstance(text, str) and text.strip():
                    items.append({"about": str(peer), "text": text.strip()})
        elif isinstance(entries, list):
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                about = entry.get("about") or entry.get("sobre") or entry.get("peer") or ""
                text = entry.get("text") or entry.get("texto") or ""
                if text.strip():
                    items.append({"about": str(about), "text": text.strip()})
        normalized[target_speaker] = items
    return sanitize_diaries(normalized) if sanitize else normalized


def compact(state: Any, name: str) -> dict[str, Any]:
    """Deterministically compact older heard turns into the sculpture's 400-token Talezo summary.

    When memory.on_stall == 'keep_memory' (default), pins the highest-scoring memory of
    every sculpture (present or gone) first so no peer is erased by louder voices or departure.
    """
    mem_cfg = state.config["memory"]
    mem = state.memory[name]
    until = max(
        len(mem["heard"]) - mem_cfg["turns_after_compaction"],
        sum(i < state.thread_start for i in mem["heard"]),
    )
    candidates = list(mem["summary"])
    remembers = next(f["remembers"] for f in state.config["sculptures"] if f["name"] == name)

    for idx in mem["heard"][mem["compacted"]:until]:
        turn = state.turns[idx]
        if turn.get("cut_off_by"):
            continue
        is_own = turn["sculpture"] == name
        if remembers == "none" or (remembers == "addressed" and not is_own and turn["target"] != name):
            continue
        text = (
            language.as_own_memory(turn["text"], turn["target"])
            if is_own
            else language.as_heard(turn["text"], turn["sculpture"], turn["target"], name)
        )
        if text and all(text != prev["text"] for prev in candidates):
            candidates.append({
                "turn": turn["turn"],
                "own": is_own,
                "text": text,
                "to_me": turn["target"] == name,
                "with_peer": (turn["target"] or turn.get("listener", "")) if is_own else turn["sculpture"],
            })

    # Score by novel content roots + addressed-to-me bonus + recency
    seen_roots: set[str] = set()
    scored: list[tuple[float, dict[str, Any]]] = []
    for offset, rec in enumerate(reversed(candidates)):
        roots = set(language.content_roots(rec["text"]))
        score = len(roots - seen_roots) + 3.0 * bool(rec["to_me"]) - offset / 10.0
        seen_roots |= roots
        scored.append((score, rec))

    ranked = [rec for _, rec in sorted(scored, key=lambda pair: -pair[0])]

    if mem_cfg["on_stall"] == "keep_memory" and mem_cfg.get("pin_fossil_memories", True):
        # Pin the single highest-scoring memory for every peer (present or vanished).
        pinned_turn_by_peer: dict[str, int] = {}
        for rec in ranked:
            peer = rec.get("with_peer")
            if peer and peer not in pinned_turn_by_peer:
                pinned_turn_by_peer[peer] = rec["turn"]
        ranked.sort(
            key=lambda rec: pinned_turn_by_peer.get(rec.get("with_peer", "")) != rec["turn"]
        )

    selected: list[dict[str, Any]] = []
    word_count = 0
    token_budget = mem_cfg["summary_tokens"]
    for rec in ranked:
        words = len(rec["text"].split())
        if (word_count + words) * TOKENS_PER_WORD <= token_budget:
            selected.append(rec)
            word_count += words

    return {
        "until": until,
        "summary": sorted(selected, key=lambda rec: rec["turn"]),
    }


def active_memory(
    state: Any,
    name: str,
    t: float,
    resume_mode: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (relevant_memories, visible_turns) currently in mind for sculpture `name`."""
    mem_cfg = state.config["memory"]
    if resume_mode == "new_topic" and mem_cfg["on_stall"] == "blank_slate":
        return [], []
    mem = state.memory[name]
    all_names = list(state.memory)
    recent_ideas = set().union(
        *(language.ideas(state.turns[i]["text"], all_names) for i in mem["heard"][-RECENT_SUPPRESS_TURNS:])
    ) if mem["heard"] else set()

    def recallable(rec: dict[str, Any]) -> bool:
        rec_ideas = language.ideas(rec["text"], all_names)
        return not (rec_ideas and rec_ideas <= recent_ideas)

    visible_turns = [
        state.turns[i]
        for i in mem["heard"][mem["compacted"]:]
        if not resume_mode and i >= state.thread_start
    ]
    in_play = {turn["sculpture"] for turn in visible_turns[-ACTIVE_TOPIC_TURNS:]} | {
        other
        for turn in visible_turns[-ACTIVE_TOPIC_TURNS:]
        for other in state.memory
        if language.mentions(turn["text"], other)
    }
    active_roots = {
        root
        for turn in visible_turns[-ACTIVE_TOPIC_TURNS:]
        for root in language.content_roots(turn["text"])
    } - COMMON_ROOTS

    known: list[dict[str, Any]] = [
        {"source": "diary", "about": e["about"], "text": e["text"]}
        for e in mem["diary"]
        if e.get("about") in in_play or not visible_turns
    ]
    known.extend(
        {"source": "own" if r["own"] else "heard", "turn": r["turn"], "text": r["text"]}
        for r in sorted(mem["summary"], key=lambda r: not r["own"])
        if not visible_turns or (active_roots & set(language.content_roots(r["text"])))
    )

    memories = [r for r in known if recallable(r)] or (known if resume_mode == "new_topic" else [])

    if mem["unspoken"]:
        memories.append({"source": "unspoken", "text": mem["unspoken"]})

    # Gentle absence remembrance after `notice_absence_s` seconds of silence from any heard peer
    absence_s = mem_cfg["notice_absence_s"]
    if absence_s > 0:
        heard_peers = dict.fromkeys(
            state.turns[i]["sculpture"]
            for i in mem["heard"]
            if state.turns[i]["sculpture"] != name
        )
        for other in heard_peers:
            heard_times = [
                state.turns[i]["t"]
                for i in mem["heard"]
                if state.turns[i]["sculpture"] == other
            ]
            if heard_times and (t - max(heard_times) >= absence_s):
                rec = {
                    "source": "absence",
                    "about": other,
                    "text": language.ABSENCE_TEMPLATE.format(other),
                }
                if recallable(rec):
                    memories.append(rec)

    if resume_mode == "new_topic":
        memories = memories[:3]

    return memories, visible_turns


def _memory_texts(memories: list[dict[str, Any]]) -> list[str]:
    out: list[str] = []
    for rec in memories:
        if rec["source"] == "unspoken":
            out.append(language.CUT_OFF_MARKER)
        out.append(rec["text"])
    return out


def format_talezo_prompt(
    speaker: str,
    listener: str,
    memories: list[str],
    dialogue: list[tuple[str, str]],
    *,
    heard_memories: list[str] | None = None,
    v2: bool = True,
) -> list[dict[str, str]]:
    """Build Talezo-9B's Speaker/Listener/Dialogue/Memory prompt format.

    When v2=True (default): uses genre-locked 1st-person system prompt, clean
    `Dialogue so far:` transcript, separate `Memory:` vs `Told:`, and assistant
    turn prefill `f"{speaker}:"`.
    When v2=False: preserves legacy v1 prompt format for controlled A/B tests.
    """
    recent = dialogue[-language.CONTEXT_TURNS:]
    if not v2:
        if recent:
            context = " | ".join(f"{who}: {text}" for who, text in recent)
        else:
            context = language.PEER_TURN0_CONTEXT.format(speaker, listener)
        if recent and recent[-1][0] != speaker:
            turn_cue = f"Partner ({recent[-1][0]}): {recent[-1][1]}"
        else:
            turn_cue = f"Address {listener} directly in {language.LANGUAGE_NAME}."
        user_block = (
            f"Speaker: {speaker} | Listener: {listener}\n"
            f"Context: {context}\n"
            f"Memory: {' '.join(memories)}\n"
            f"{turn_cue}"
        )
        return [
            {"role": "system", "content": language.TALEZO_SYSTEM_PROMPT_V1},
            {"role": "user", "content": user_block},
            {"role": "assistant", "content": ""},
        ]

    lines = [f"Speaker: {speaker} | Listener: {listener}"]
    if memories:
        lines.append(f"Memory: {' '.join(memories)}")
    if heard_memories:
        lines.append(f"Told: {' '.join(heard_memories)}")
    if recent:
        dial_block = "\n".join(f"{who}: {text}" for who, text in recent)
        lines.append(f"Dialogue so far:\n{dial_block}")
    else:
        lines.append(f"Context: {language.PEER_TURN0_CONTEXT.format(speaker, listener)}")
    return [
        {"role": "system", "content": language.TALEZO_SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(lines)},
        {"role": "assistant", "content": f"{speaker}:"},
    ]


def format_room_prompt(
    speaker: str,
    own_memories: list[str],
    heard_memories: list[str],
    dialogue: list[tuple[str, str]],
    profile: str = "",
) -> list[dict[str, str]]:
    """Build multi-turn room chat prompt format (alternative to 'talezo' format)."""
    h_speaker, h_memory, h_told, h_profile = language.ROOM_HEADERS
    header_lines = [
        f"{label}: " + " | ".join(lines)
        for label, lines in (
            (h_profile, [profile] if profile else []),
            (h_memory, own_memories),
            (h_told, heard_memories),
        )
        if lines
    ]
    if header_lines:
        header_lines.insert(0, f"{h_speaker}: {speaker}")
    messages: list[dict[str, str]] = [
        {"role": "system", "content": "\n".join([language.ROOM_SYSTEM_PROMPT, *header_lines])}
    ]
    for who, text in dialogue:
        role = "assistant" if who == speaker else "user"
        line = f"{who}: {text}" if who else text
        if role == "assistant" and len(messages) == 1:
            messages.append({"role": "user", "content": EMPTY_USER_TURN})
        if messages[-1]["role"] == role:
            messages[-1]["content"] += "\n" + line
        else:
            messages.append({"role": role, "content": line})
    if messages[-1]["role"] != "user":
        messages.append({"role": "user", "content": EMPTY_USER_TURN})
    messages.append({"role": "assistant", "content": f"{speaker}:"})
    return messages


def build_prompt_with_memories(
    state: Any,
    name: str,
    t: float,
    resume_mode: str | None = None,
    listener: str = "",
) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """Construct the model prompt and return (messages, injected_memory_records)."""
    memories, turns = active_memory(state, name, t, resume_mode)
    dialogue = [(turn["sculpture"], visible_text(turn)) for turn in turns]
    if state.config["prompt_format"] == "talezo":
        v2 = bool(state.config.get("model", {}).get("talezo_v2_prompt", True))
        if not v2:
            diary_about_listener = next(
                (e["text"] for e in state.memory[name]["diary"] if e.get("about") == listener),
                language.DEFAULT_DIARY_TEMPLATE.format(listener),
            )
            other_recs = [r for r in memories if r["source"] != "diary"]
            other_memories = _memory_texts(other_recs)
            injected = [{"source": "diary", "about": listener, "text": diary_about_listener}, *other_recs]
            return format_talezo_prompt(name, listener, [diary_about_listener, *other_memories], dialogue, v2=False), injected

        # Respect active_memory() suppression & blank_slate; avoid dumping all 5 diaries on Turn 0
        injected = list(memories)
        if not turns and resume_mode is None:
            listener_diaries = [r for r in injected if r["source"] == "diary" and r.get("about") == listener]
            non_diaries = [r for r in injected if r["source"] != "diary"]
            injected = [*listener_diaries, *non_diaries]
        if resume_mode == "new_topic":
            injected = injected[:3]
        own_mems = _memory_texts([r for r in injected if r["source"] != "heard"])
        heard_mems = [r["text"] for r in injected if r["source"] == "heard"]
        return format_talezo_prompt(name, listener, own_mems, dialogue, heard_memories=heard_mems, v2=True), injected

    profile = next(f["profile"] for f in state.config["sculptures"] if f["name"] == name)
    own_mems = _memory_texts([r for r in memories if r["source"] != "heard"])
    heard_mems = [r["text"] for r in memories if r["source"] == "heard"]
    return format_room_prompt(name, own_mems, heard_mems, dialogue, profile), memories


def build_prompt(
    state: Any,
    name: str,
    t: float,
    resume_mode: str | None = None,
    listener: str = "",
) -> list[dict[str, str]]:
    """Construct the model prompt for sculpture `name` in the configured prompt format."""
    prompt, _ = build_prompt_with_memories(state, name, t, resume_mode, listener)
    return prompt
