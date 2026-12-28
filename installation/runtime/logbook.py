"""Hash-chained JSONL session logbook, deterministic state folding, and invariant auditor."""
from __future__ import annotations

import fcntl
import json
import os
import threading
from pathlib import Path
from typing import Any, Iterable

from .config import complete_config, config_hash


class Logbook:
    """Hash-chained JSONL event log. Truncated crash tails are discarded; tampering raises ValueError."""

    def __init__(self, path: str | Path, read_only: bool = False):
        self.path = Path(path)
        self.events: list[dict[str, Any]] = []
        self._last_hash = ""
        self._lock = threading.RLock()
        self._file = None
        valid_bytes = 0

        if read_only and not self.path.exists():
            raise FileNotFoundError(f"No session logbook found in {self.path.parent}")
        if self.path.exists():
            raw = self.path.read_bytes()
            for line in raw.splitlines(keepends=True):
                if not line.endswith(b"\n"):
                    break
                record = json.loads(line.decode("utf-8"))
                digest = record.pop("hash")
                if record.get("prev") != self._last_hash or config_hash(record) != digest:
                    raise ValueError(f"Logbook tampered at event {len(self.events)}")
                self._last_hash = digest
                self.events.append(record)
                valid_bytes += len(line)

        if not read_only:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._file = self.path.open("ab")
            try:
                fcntl.flock(self._file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                self._file.close()
                raise RuntimeError("Another process is already writing to this session logbook") from None
            self._file.truncate(valid_bytes)

    def append(self, event_type: str, **data: Any) -> dict[str, Any]:
        with self._lock:
            if self._file is None:
                raise RuntimeError("Cannot append to a read-only logbook")
            record: dict[str, Any] = {
                "n": len(self.events),
                "prev": self._last_hash,
                "type": event_type,
                **data,
            }
            digest = config_hash(record)
            line = json.dumps({**record, "hash": digest}, ensure_ascii=False).encode("utf-8") + b"\n"
            self._file.write(line)
            self._file.flush()
            os.fsync(self._file.fileno())
            self.events.append(record)
            self._last_hash = digest
            return record

    def close(self) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None


class SessionState:
    """Deterministic fold of a Logbook's events."""

    def __init__(self, events: Iterable[dict[str, Any]] = ()):
        self.config: dict[str, Any] | None = None
        self.seed: int | None = None
        self.opening_utc: float | None = None
        self.duration_s: float = 0.0
        self.present: list[str] = []
        self.departures: dict[str, float] = {}
        self.turns: list[dict[str, Any]] = []
        self.frontier_s: float = 0.0
        self.turn_index: int = 0
        self.thread_start: int = 0
        self.pending_request: dict[str, Any] | None = None
        self.floor_taker: str | None = None
        self.memory: dict[str, dict[str, Any]] = {}
        self.offers: dict[str, int] = {}
        self.stalled: dict[str, int] = {}
        self.reading: dict[str, Any] | None = None
        self.finished: bool = False
        for event in events:
            self.apply(event)

    def apply(self, event: dict[str, Any]) -> dict[str, Any]:
        handler = getattr(self, "_on_" + event["type"], None)
        if handler is not None:
            handler(event)
        return event

    def _on_start(self, ev: dict[str, Any]) -> None:
        self.config = complete_config(ev["config"])
        self.seed = ev["seed"]
        self.opening_utc = ev["opening_utc"]
        self.departures = dict(ev["departures"])
        self.duration_s = float(self.config["duration_h"]) * 3600.0
        for fig in self.config["sculptures"]:
            name = fig["name"]
            self.present.append(name)
            self.offers[name] = -1
            self.memory[name] = {
                "diary": ev.get("diaries", {}).get(name, []),
                "summary": [],
                "heard": [],
                "unspoken": None,
                "compacted": 0,
            }

    def _on_departure(self, ev: dict[str, Any]) -> None:
        name = ev["sculpture"]
        if name in self.present:
            self.present.remove(name)
        if self.floor_taker == name:
            self.floor_taker = None

    def _on_arbitration(self, ev: dict[str, Any]) -> None:
        self.reading = ev

    def _on_request(self, ev: dict[str, Any]) -> None:
        self.pending_request = ev

    def _close_turn(self, ev: dict[str, Any]) -> None:
        self.pending_request = None
        self.turn_index = ev["turn"] + 1
        self.offers[ev["sculpture"]] = ev["turn"]
        self.frontier_s = ev["t"] + ev["duration"]
        if self.floor_taker == ev["sculpture"]:
            self.floor_taker = None

    def _on_silence(self, ev: dict[str, Any]) -> None:
        self._close_turn(ev)

    def _on_failure(self, ev: dict[str, Any]) -> None:
        self._close_turn(ev)
        if ev.get("reason") == "no_valid_turn":
            who = ev["sculpture"]
            self.stalled[who] = self.stalled.get(who, 0) + 1

    def _on_turn(self, ev: dict[str, Any]) -> None:
        self._close_turn(ev)
        if ev.get("resume_mode"):
            self.thread_start = len(self.turns)
        self.turns.append(ev)
        self.stalled = {}
        turn_pos = len(self.turns) - 1
        for name in [ev["sculpture"], *ev["listeners"]]:
            self.memory[name]["heard"].append(turn_pos)
        self.memory[ev["sculpture"]]["unspoken"] = ev.get("unspoken")
        self.floor_taker = ev.get("cut_off_by")

    def _on_compaction(self, ev: dict[str, Any]) -> None:
        mem = self.memory[ev["sculpture"]]
        mem["summary"] = ev["summary"]
        mem["compacted"] = ev["until"]

    def _on_end(self, ev: dict[str, Any]) -> None:
        self.finished = True


def audit_logbook(path: str | Path) -> tuple[list[str], dict[str, int], SessionState]:
    """Audit a saved session logbook against all installation invariants.

    Returns (violations, event_counts, final_state).
    """
    events = Logbook(path, read_only=True).events
    violations: list[str] = []
    counts: dict[str, int] = {}
    state = SessionState()
    prev_end_s = 0.0
    requested_turns: set[int] = set()

    for ev in events:
        etype = ev["type"]
        counts[etype] = counts.get(etype, 0) + 1

        if etype == "request":
            if ev["turn"] in requested_turns:
                violations.append(f"turn {ev['turn']}: requested twice")
            requested_turns.add(ev["turn"])
            prompt_blob = json.dumps(ev["prompt"], ensure_ascii=False)
            witnessed = {state.turns[i]["turn"] for i in state.memory[ev["sculpture"]]["heard"]}
            if any("turn" in m and m["turn"] not in witnessed for m in ev.get("memories", ())):
                violations.append(f"turn {ev['turn']}: recalled an unwitnessed turn")
            # True Cut-Off privacy: another sculpture's unspoken tail must never leak
            for other in state.memory:
                unspoken = state.memory[other]["unspoken"]
                if (
                    other != ev["sculpture"]
                    and unspoken
                    and len(unspoken.split()) > 2
                    and unspoken in prompt_blob
                    and not any(unspoken in t["text"] for t in state.turns)
                ):
                    violations.append(f"turn {ev['turn']}: leaked unspoken tail of {other}")

        elif etype == "turn":
            who = ev["sculpture"]
            if who not in state.present or ev["t"] >= state.departures.get(who, float("inf")):
                violations.append(f"turn {ev['turn']}: {who} spoke after disappearing")
            if set(ev["listeners"]) - set(state.present):
                violations.append(f"turn {ev['turn']}: absent sculpture listed as listener")
            if ev.get("delivered") and ev["target"] not in ev["listeners"]:
                violations.append(f"turn {ev['turn']}: impossible delivery to {ev['target']}")
            if ev["t"] < prev_end_s - 0.001:
                violations.append(f"turn {ev['turn']}: started before previous turn ended")
            if ev["attempts"] and ev["attempts"][-1]["rejections"]:
                violations.append(f"turn {ev['turn']}: committed a rejected utterance")
            prev_end_s = ev["t"] + ev["duration"]

        state.apply(ev)

    if state.finished and state.config and len(state.config["sculptures"]) >= 2 and len(state.present) != 1:
        violations.append(f"session finished with {len(state.present)} voices instead of 1")

    return violations, counts, state
