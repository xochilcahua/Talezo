"""Read-only audience QR archive web server for After the Last Voice (Talezo Archive).

Serves finished exhibition days from ``root/sessions/*/archive.jsonl`` (and
``root/jornadas/*/archivo.jsonl`` for compatibility) on port 8766 using Python's
standard library ``ThreadingHTTPServer``.

Strictly audience-facing:
- Zero audio files or ``<audio>`` players (sound exists only live in the gallery).
- Zero backstage metadata (no configs, model names, LoRAs, memories, or failures).
- Supports static HTML export for offline previews and archival snapshots.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import html
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import unquote, urlparse

DEFAULT_PORT = 8766
DEFAULT_HOST = "127.0.0.1"

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")

_MONTHS_EN = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

_MONTHS_ES = (
    "",
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


@dataclass(frozen=True)
class ArchiveTurn:
    """A single public spoken turn in a finished day."""

    turn_id: int
    t: float
    speaker: str
    original: str
    recipient: str = ""
    interrupted: bool = False
    translation_en: str = ""
    translation_es: str = ""
    gloss_en: str = ""
    gloss_es: str = ""

    def to_public_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kind": "turn",
            "turn": self.turn_id,
            "t": round(self.t, 3),
            "time": format_elapsed(self.t),
            "speaker": self.speaker,
            "original": self.original,
        }
        if self.recipient:
            payload["recipient"] = self.recipient
        if self.interrupted:
            payload["interrupted"] = True
        if self.translation_en or self.translation_es:
            payload["translation"] = {
                "en": self.translation_en,
                "es": self.translation_es,
            }
        if self.gloss_en or self.gloss_es:
            payload["gloss"] = {
                "en": self.gloss_en,
                "es": self.gloss_es,
            }
        return payload


@dataclass(frozen=True)
class SilenceEvent:
    """Poetic marker when a sculpture falls silent for the rest of the day."""

    sculpture: str
    t: float

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "kind": "silence",
            "sculpture": self.sculpture,
            "t": round(self.t, 3),
            "time": format_elapsed(self.t),
        }


@dataclass(frozen=True)
class DayEndEvent:
    """Closing marker at the end of a finished day."""

    t: float

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "kind": "end",
            "t": round(self.t, 3),
            "time": format_elapsed(self.t),
        }


TimelineEntry = ArchiveTurn | SilenceEvent | DayEndEvent


@dataclass
class SessionArchive:
    """Public, audience-safe representation of one finished exhibition day."""

    session_id: str
    opened_utc: float | None = None
    duration_s: float = 0.0
    sculptures: list[str] = field(default_factory=list)
    entries: list[TimelineEntry] = field(default_factory=list)

    @property
    def turn_count(self) -> int:
        return sum(1 for item in self.entries if isinstance(item, ArchiveTurn))

    @property
    def silence_count(self) -> int:
        return sum(1 for item in self.entries if isinstance(item, SilenceEvent))

    def date_labels(self) -> tuple[str, str]:
        dt = _resolve_session_datetime(self.session_id, self.opened_utc)
        if dt is None:
            return (self.session_id, self.session_id)
        en = f"{_MONTHS_EN[dt.month]} {dt.day}, {dt.year}"
        es = f"{dt.day} de {_MONTHS_ES[dt.month]} de {dt.year}"
        return (en, es)

    def to_summary_dict(self) -> dict[str, Any]:
        date_en, date_es = self.date_labels()
        return {
            "id": self.session_id,
            "date": {"en": date_en, "es": date_es},
            "duration_s": round(self.duration_s, 1),
            "duration": format_elapsed(self.duration_s),
            "turn_count": self.turn_count,
            "sculptures": list(self.sculptures),
        }

    def to_public_dict(self) -> dict[str, Any]:
        data = self.to_summary_dict()
        data["entries"] = [entry.to_public_dict() for entry in self.entries]
        return data


def format_elapsed(seconds: float) -> str:
    """Format elapsed seconds since opening as ``HH:MM``."""
    total = max(0, int(round(seconds)))
    hours = total // 3600
    minutes = (total % 3600) // 60
    return f"{hours:02d}:{minutes:02d}"


def _resolve_session_datetime(session_id: str, opened_utc: float | None) -> datetime | None:
    if opened_utc is not None:
        try:
            return datetime.fromtimestamp(float(opened_utc), tz=timezone.utc)
        except (TypeError, ValueError, OSError):
            pass
    # Fallback: parse compact ISO timestamps like 20261225T122921Z or 2026-12-25.
    match = re.search(r"(\d{4})-?(\d{2})-?(\d{2})", session_id)
    if match:
        try:
            return datetime(
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3)),
                tzinfo=timezone.utc,
            )
        except ValueError:
            return None
    return None


def _iter_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not path.is_file():
        return records
    with path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                records.append(obj)
    return records


def _extract_bilingual(value: Any) -> tuple[str, str]:
    if isinstance(value, dict):
        en = str(value.get("en") or "").strip()
        es = str(value.get("es") or "").strip()
        return (en, es)
    if isinstance(value, str):
        text = value.strip()
        return (text, text)
    return ("", "")


def _parse_archive_turn(rec: dict[str, Any], fallback_idx: int) -> ArchiveTurn | None:
    speaker = str(rec.get("escultura") or rec.get("sculpture") or rec.get("speaker") or "").strip()
    original = str(rec.get("original") or rec.get("texto") or rec.get("text") or "").strip()
    if not speaker or not original:
        return None
    turn_raw = rec.get("turno", rec.get("turn", fallback_idx))
    try:
        turn_id = int(turn_raw)
    except (TypeError, ValueError):
        turn_id = fallback_idx
    try:
        t = float(rec.get("t", rec.get("timestamp", 0.0)))
    except (TypeError, ValueError):
        t = 0.0
    recipient = str(rec.get("destino") or rec.get("recipient") or rec.get("to") or "").strip()
    interrupted = bool(rec.get("cortado_por") or rec.get("interrupted_by") or rec.get("interrupted"))
    if interrupted and not original.endswith(("...", "\u2026")):
        original = f"{original} \u2026"
    elif original.endswith("..."):
        original = f"{original[:-3].rstrip()} \u2026"

    tr_en, tr_es = _extract_bilingual(rec.get("traduccion") or rec.get("translation"))
    gl_en, gl_es = _extract_bilingual(rec.get("glosa") or rec.get("gloss"))

    return ArchiveTurn(
        turn_id=turn_id,
        t=t,
        speaker=speaker,
        original=original,
        recipient=recipient,
        interrupted=interrupted,
        translation_en=tr_en,
        translation_es=tr_es,
        gloss_en=gl_en,
        gloss_es=gl_es,
    )


def _find_archive_file(session_dir: Path) -> Path | None:
    for name in ("archive.jsonl", "archivo.jsonl"):
        candidate = session_dir / name
        if candidate.is_file():
            return candidate
    return None


def _find_journal_file(session_dir: Path) -> Path | None:
    for name in ("journal.jsonl", "diario.jsonl", "events.jsonl"):
        candidate = session_dir / name
        if candidate.is_file():
            return candidate
    return None


def load_session(session_dir: Path, *, include_untranslated: bool = False) -> SessionArchive:
    """Load a finished exhibition day into an audience-safe ``SessionArchive``.

    Reads translated turns from ``archive.jsonl`` / ``archivo.jsonl`` and
    supplements opening date, disappearance timestamps, and end-of-day markers
    from a sibling ``journal.jsonl`` / ``diario.jsonl`` when present. When
    ``include_untranslated`` is True, spoken turns present only in the journal
    are merged in alongside the archived translations.
    """
    archive_path = _find_archive_file(session_dir)
    journal_path = _find_journal_file(session_dir)

    archive_records = _iter_jsonl(archive_path) if archive_path else []
    journal_records = _iter_jsonl(journal_path) if journal_path else []

    opened_utc: float | None = None
    sculptures_order: list[str] = []
    turns_by_id: dict[int, ArchiveTurn] = {}
    silences: dict[str, SilenceEvent] = {}
    day_end: DayEndEvent | None = None

    def _note_sculpture(name: str) -> None:
        if name and name not in sculptures_order:
            sculptures_order.append(name)

    # 1. Inspect archive records (turns, and any optional embedded silence/end markers).
    for idx, rec in enumerate(archive_records):
        kind = str(rec.get("tipo") or rec.get("type") or rec.get("kind") or "").strip().lower()
        if kind in ("desaparicion", "disappearance", "silence"):
            name = str(rec.get("escultura") or rec.get("sculpture") or "").strip()
            if name:
                t = float(rec.get("t", 0.0))
                silences[name] = SilenceEvent(sculpture=name, t=t)
                _note_sculpture(name)
            continue
        if kind in ("fin", "end", "close"):
            t = float(rec.get("t", 0.0))
            day_end = DayEndEvent(t=t)
            continue
        if kind in ("inicio", "start", "meta"):
            if rec.get("apertura_utc") is not None or rec.get("opened_utc") is not None:
                opened_utc = float(rec.get("apertura_utc") or rec.get("opened_utc"))
            continue

        turn = _parse_archive_turn(rec, idx)
        if turn is not None:
            turns_by_id[turn.turn_id] = turn
            _note_sculpture(turn.speaker)

    # 2. Supplement safe archival timeline data from sibling journal (never backstage fields).
    for idx, rec in enumerate(journal_records):
        kind = str(rec.get("tipo") or rec.get("type") or "").strip().lower()
        if kind in ("inicio", "start"):
            if opened_utc is None:
                raw_open = rec.get("apertura_utc") or rec.get("opened_utc")
                if raw_open is not None:
                    try:
                        opened_utc = float(raw_open)
                    except (TypeError, ValueError):
                        pass
            cfg = rec.get("config")
            if isinstance(cfg, dict):
                for sc in cfg.get("esculturas") or cfg.get("sculptures") or []:
                    if isinstance(sc, dict):
                        _note_sculpture(str(sc.get("nombre") or sc.get("name") or "").strip())
            continue

        if kind in ("desaparicion", "disappearance", "silence"):
            name = str(rec.get("escultura") or rec.get("sculpture") or "").strip()
            if name and name not in silences:
                try:
                    t = float(rec.get("t", 0.0))
                except (TypeError, ValueError):
                    t = 0.0
                silences[name] = SilenceEvent(sculpture=name, t=t)
                _note_sculpture(name)
            continue

        if kind in ("fin", "end", "close"):
            try:
                t = float(rec.get("t", 0.0))
            except (TypeError, ValueError):
                t = 0.0
            if day_end is None or t > day_end.t:
                day_end = DayEndEvent(t=t)
            continue

        if include_untranslated and kind in ("turno", "turn"):
            turn = _parse_archive_turn(rec, idx)
            if turn is not None and turn.turn_id not in turns_by_id:
                turns_by_id[turn.turn_id] = turn
                _note_sculpture(turn.speaker)

    # 3. Build chronologically ordered timeline: turns + silence dividers + closing marker.
    def _sort_key(item: TimelineEntry) -> tuple[float, int, int]:
        if isinstance(item, ArchiveTurn):
            return (item.t, 0, item.turn_id)
        if isinstance(item, SilenceEvent):
            return (item.t, 1, 0)
        return (item.t, 2, 0)

    entries: list[TimelineEntry] = []
    entries.extend(turns_by_id.values())
    entries.extend(silences.values())
    if day_end is not None:
        entries.append(day_end)
    entries.sort(key=_sort_key)

    max_t = 0.0
    if day_end is not None:
        max_t = day_end.t
    elif entries:
        max_t = max(item.t for item in entries)

    return SessionArchive(
        session_id=session_dir.name,
        opened_utc=opened_utc,
        duration_s=max_t,
        sculptures=sculptures_order,
        entries=entries,
    )


def _is_finished_session_dir(session_dir: Path) -> bool:
    """A day is publishable once it has a non-empty archive.jsonl / archivo.jsonl."""
    archive_file = _find_archive_file(session_dir)
    if archive_file is None:
        return False
    try:
        return archive_file.stat().st_size > 0
    except OSError:
        return False


def discover_finished_sessions(root: Path) -> list[SessionArchive]:
    """Discover all finished archived days under ``root/sessions/*`` or ``root/jornadas/*``."""
    search_bases: list[Path] = []
    for subdir in ("sessions", "jornadas"):
        candidate = root / subdir
        if candidate.is_dir():
            search_bases.append(candidate)
    if not search_bases and root.is_dir():
        search_bases.append(root)

    seen_ids: set[str] = set()
    sessions: list[SessionArchive] = []
    for base in search_bases:
        for child in sorted(base.iterdir(), reverse=True):
            if not child.is_dir():
                continue
            if not _SAFE_ID_RE.match(child.name) or child.name in seen_ids:
                continue
            if not _is_finished_session_dir(child):
                continue
            seen_ids.add(child.name)
            sessions.append(load_session(child))
    return sessions


def _find_session_dir(root: Path, session_id: str) -> Path | None:
    if not _SAFE_ID_RE.match(session_id):
        return None
    for candidate in (root / "sessions" / session_id, root / "jornadas" / session_id, root / session_id):
        if candidate.is_dir() and _is_finished_session_dir(candidate):
            return candidate
    return None


# ---------------------------------------------------------------------------
# Gallery-grade HTML rendering (Museum-catalogue minimalism)
# ---------------------------------------------------------------------------

_BASE_CSS = """
:root {
  --bg: #f6f3ec;
  --surface: #eeeadf;
  --surface-hover: #e6e1d4;
  --ink: #1b1a17;
  --ink-secondary: #4e4b43;
  --ink-muted: #827d72;
  --rule: rgba(27, 26, 23, 0.11);
  --rule-strong: rgba(27, 26, 23, 0.24);
  --accent: #6e573f;
  --font-serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", "Segoe UI", system-ui, sans-serif;
  --font-mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #12110f;
    --surface: #1b1a17;
    --surface-hover: #24221e;
    --ink: #ebe7de;
    --ink-secondary: #b5b0a4;
    --ink-muted: #7c776c;
    --rule: rgba(235, 231, 222, 0.10);
    --rule-strong: rgba(235, 231, 222, 0.24);
    --accent: #c7ad8e;
  }
}

:root[data-theme="dark"] {
  --bg: #12110f;
  --surface: #1b1a17;
  --surface-hover: #24221e;
  --ink: #ebe7de;
  --ink-secondary: #b5b0a4;
  --ink-muted: #7c776c;
  --rule: rgba(235, 231, 222, 0.10);
  --rule-strong: rgba(235, 231, 222, 0.24);
  --accent: #c7ad8e;
}

*, *::before, *::after {
  box-sizing: border-box;
}

html {
  -webkit-text-size-adjust: 100%;
  background: var(--bg);
  color: var(--ink);
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

.page {
  max-width: 42rem;
  margin: 0 auto;
  padding: clamp(1.25rem, 4vw, 2.75rem) clamp(1.15rem, 5vw, 2.25rem) 5rem;
}

/* Top utility bar */
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 1.5rem;
  margin-bottom: 1.75rem;
  border-bottom: 1px solid var(--rule);
  font-size: 0.78rem;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
}

.back-link {
  color: var(--ink-secondary);
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  transition: color 140ms ease;
}

.back-link:hover {
  color: var(--ink);
}

.topbar-kicker {
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-size: 0.69rem;
  color: var(--ink-muted);
}

.controls-right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

.lang-switch {
  display: inline-flex;
  align-items: center;
  background: var(--surface);
  border: 1px solid var(--rule);
  border-radius: 999px;
  padding: 2px;
}

.lang-btn {
  appearance: none;
  border: 0;
  background: transparent;
  color: var(--ink-muted);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 500;
  letter-spacing: 0.04em;
  padding: 0.24rem 0.62rem;
  border-radius: 999px;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease;
}

.lang-btn[aria-pressed="true"] {
  background: var(--bg);
  color: var(--ink);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.theme-btn {
  appearance: none;
  border: 1px solid var(--rule);
  background: transparent;
  color: var(--ink-muted);
  width: 1.9rem;
  height: 1.9rem;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 0.85rem;
  line-height: 1;
  transition: border-color 140ms ease, color 140ms ease;
}

.theme-btn:hover {
  border-color: var(--rule-strong);
  color: var(--ink);
}

/* Header / Exhibition Masthead */
.masthead {
  margin-bottom: 2.25rem;
}

.title {
  margin: 0;
  font-family: var(--font-serif);
  font-weight: 400;
  font-size: clamp(1.75rem, 5.5vw, 2.35rem);
  line-height: 1.18;
  letter-spacing: -0.012em;
  color: var(--ink);
}

.subtitle {
  display: block;
  margin-top: 0.35rem;
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.16em;
  color: var(--accent);
}

.meta-line {
  margin: 1.1rem 0 0.65rem;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem 0.9rem;
  font-size: 0.86rem;
  color: var(--ink-secondary);
}

.meta-date {
  font-family: var(--font-serif);
  font-style: italic;
  font-size: 1rem;
  color: var(--ink);
}

.meta-dot {
  color: var(--ink-muted);
  opacity: 0.6;
}

.archival-note {
  margin: 0;
  max-width: 36rem;
  font-size: 0.92rem;
  line-height: 1.62;
  color: var(--ink-secondary);
}

/* Filter & Search Bar */
.filter-bar {
  position: sticky;
  top: 0;
  z-index: 10;
  background: color-mix(in srgb, var(--bg) 92%, transparent);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  padding: 0.85rem 0 0.9rem;
  margin: 0 0 1.25rem;
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
}

.search-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 0.7rem;
}

.search-input {
  flex: 1;
  min-width: 0;
  appearance: none;
  border: 0;
  border-bottom: 1px solid var(--rule-strong);
  background: transparent;
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 0.9rem;
  padding: 0.32rem 0.1rem;
  border-radius: 0;
  outline: none;
  transition: border-color 140ms ease;
}

.search-input::placeholder {
  color: var(--ink-muted);
}

.search-input:focus {
  border-bottom-color: var(--accent);
}

.search-count {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-muted);
  white-space: nowrap;
}

.clear-btn {
  appearance: none;
  border: 0;
  background: transparent;
  color: var(--ink-muted);
  font-family: var(--font-sans);
  font-size: 0.75rem;
  cursor: pointer;
  padding: 0.2rem 0.35rem;
  display: none;
}

.clear-btn.visible {
  display: inline-block;
}

.clear-btn:hover {
  color: var(--ink);
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.chip {
  appearance: none;
  border: 1px solid var(--rule);
  background: transparent;
  color: var(--ink-secondary);
  font-family: var(--font-sans);
  font-size: 0.76rem;
  letter-spacing: 0.03em;
  padding: 0.26rem 0.68rem;
  border-radius: 999px;
  cursor: pointer;
  transition: background 140ms ease, border-color 140ms ease, color 140ms ease;
}

.chip:hover {
  background: var(--surface);
  color: var(--ink);
}

.chip[aria-pressed="true"] {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--bg);
}

/* Transcript Stream */
.transcript {
  display: flex;
  flex-direction: column;
}

.turn {
  padding: 1.45rem 0;
  border-bottom: 1px solid var(--rule);
}

.turn:first-child {
  padding-top: 0.85rem;
}

.turn[hidden],
.silence-divider[hidden],
.day-end-divider[hidden] {
  display: none;
}

.turn-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.55rem;
}

.speaker-wrap {
  display: inline-flex;
  align-items: baseline;
  gap: 0.45rem;
}

.speaker {
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.11em;
  text-transform: uppercase;
  color: var(--accent);
}

.recipient {
  font-size: 0.74rem;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
}

.timestamp {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
  color: var(--ink-muted);
  flex-shrink: 0;
}

.talezo-line {
  margin: 0;
  font-family: var(--font-serif);
  font-size: clamp(1.08rem, 3.2vw, 1.2rem);
  line-height: 1.56;
  color: var(--ink);
  letter-spacing: 0.005em;
  word-wrap: break-word;
}

.translation {
  margin: 0.55rem 0 0;
  font-family: var(--font-sans);
  font-size: 0.94rem;
  line-height: 1.6;
  color: var(--ink-secondary);
}

/* Collapsible Word Gloss */
.gloss-details {
  margin-top: 0.65rem;
}

.gloss-summary {
  list-style: none;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.75rem;
  letter-spacing: 0.04em;
  color: var(--ink-muted);
  cursor: pointer;
  user-select: none;
  padding: 0.12rem 0;
  transition: color 140ms ease;
}

.gloss-summary::-webkit-details-marker {
  display: none;
}

.gloss-summary::before {
  content: "+";
  font-family: var(--font-mono);
  font-size: 0.8rem;
  width: 0.75rem;
  display: inline-block;
  color: var(--ink-muted);
}

.gloss-details[open] > .gloss-summary::before {
  content: "\2212";
}

.gloss-summary:hover {
  color: var(--ink-secondary);
}

.gloss-body {
  margin-top: 0.45rem;
  padding: 0.7rem 0.9rem;
  background: var(--surface);
  border-left: 2px solid var(--rule-strong);
  font-size: 0.83rem;
  line-height: 1.62;
  color: var(--ink-secondary);
}

/* Poetic Silence & Day-End Dividers */
.silence-divider,
.day-end-divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.9rem;
  margin: 2.35rem 0;
  padding: 0.4rem 0;
  text-align: center;
  color: var(--ink-muted);
}

.silence-divider::before,
.silence-divider::after,
.day-end-divider::before,
.day-end-divider::after {
  content: "";
  flex: 1;
  height: 1px;
  background: var(--rule);
  max-width: 6.5rem;
}

.silence-text {
  font-family: var(--font-serif);
  font-style: italic;
  font-size: 0.94rem;
  letter-spacing: 0.015em;
  color: var(--ink-muted);
}

.day-end-divider {
  margin-top: 2.75rem;
  margin-bottom: 1.5rem;
}

/* Empty filter state */
.empty-state {
  display: none;
  padding: 3rem 0;
  text-align: center;
  font-family: var(--font-serif);
  font-style: italic;
  color: var(--ink-muted);
}

.empty-state.visible {
  display: block;
}

/* Archive Index List */
.day-list {
  display: flex;
  flex-direction: column;
  border-top: 1px solid var(--rule);
}

.day-card {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.35rem 0.25rem;
  border-bottom: 1px solid var(--rule);
  text-decoration: none;
  color: inherit;
  transition: background 140ms ease, padding-left 140ms ease;
}

.day-card:hover {
  background: var(--surface);
  padding-left: 0.65rem;
  padding-right: 0.65rem;
}

.day-card-title {
  font-family: var(--font-serif);
  font-size: 1.15rem;
  color: var(--ink);
  display: block;
}

.day-card-meta {
  font-size: 0.82rem;
  color: var(--ink-muted);
  margin-top: 0.2rem;
  display: block;
}

.day-card-arrow {
  font-size: 0.9rem;
  color: var(--ink-muted);
  flex-shrink: 0;
}

/* Footer Colophon */
.colophon {
  margin-top: 3rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--rule);
  font-size: 0.78rem;
  color: var(--ink-muted);
  text-align: center;
  letter-spacing: 0.02em;
}

/* Bilingual visibility controlled via html[data-lang] */
html[data-lang="en"] .lang-es { display: none !important; }
html[data-lang="es"] .lang-en { display: none !important; }

@media (max-width: 480px) {
  .turn {
    padding: 1.25rem 0;
  }
  .silence-divider,
  .day-end-divider {
    margin: 1.85rem 0;
  }
}
""".strip()

_CLIENT_JS = """
(function () {
  var root = document.documentElement;
  var langButtons = document.querySelectorAll('[data-set-lang]');
  var themeBtn = document.getElementById('theme-toggle');
  var searchInput = document.getElementById('search-input');
  var clearBtn = document.getElementById('clear-search');
  var countEl = document.getElementById('search-count');
  var chips = document.querySelectorAll('[data-speaker-chip]');
  var turns = document.querySelectorAll('.turn');
  var silences = document.querySelectorAll('.silence-divider');
  var endDivider = document.querySelector('.day-end-divider');
  var emptyState = document.getElementById('empty-state');

  var activeSpeaker = 'all';

  function setLang(lang) {
    if (lang !== 'en' && lang !== 'es') lang = 'en';
    root.setAttribute('data-lang', lang);
    root.setAttribute('lang', lang);
    langButtons.forEach(function (btn) {
      btn.setAttribute('aria-pressed', btn.getAttribute('data-set-lang') === lang ? 'true' : 'false');
    });
    if (searchInput) {
      var ph = searchInput.getAttribute('data-placeholder-' + lang);
      if (ph) searchInput.setAttribute('placeholder', ph);
    }
    try { localStorage.setItem('talezo_archive_lang', lang); } catch (e) {}
    applyFilter();
  }

  function currentTheme() {
    var explicit = root.getAttribute('data-theme');
    if (explicit === 'dark' || explicit === 'light') return explicit;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function updateThemeButton() {
    if (!themeBtn) return;
    var isDark = currentTheme() === 'dark';
    themeBtn.textContent = isDark ? '\u2600' : '\u263d';
    themeBtn.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
  }

  function applyFilter() {
    if (!turns.length) return;
    var q = searchInput ? searchInput.value.trim().toLowerCase() : '';
    var lang = root.getAttribute('data-lang') || 'en';
    var visibleCount = 0;

    if (clearBtn) {
      clearBtn.classList.toggle('visible', q.length > 0 || activeSpeaker !== 'all');
    }

    turns.forEach(function (el) {
      var speaker = el.getAttribute('data-speaker') || '';
      var matchSpeaker = activeSpeaker === 'all' || speaker === activeSpeaker;
      var matchQuery = true;
      if (q) {
        var hay = (el.getAttribute('data-search') || '');
        matchQuery = hay.indexOf(q) !== -1;
      }
      var show = matchSpeaker && matchQuery;
      el.hidden = !show;
      if (show) visibleCount += 1;
    });

    silences.forEach(function (el) {
      var who = el.getAttribute('data-sculpture') || '';
      if (q) {
        el.hidden = (who.indexOf(q) === -1);
      } else {
        el.hidden = (activeSpeaker !== 'all' && who !== activeSpeaker);
      }
    });

    if (endDivider) {
      endDivider.hidden = Boolean(q) || activeSpeaker !== 'all';
    }

    if (emptyState) {
      emptyState.classList.toggle('visible', visibleCount === 0);
    }

    if (countEl) {
      if (q || activeSpeaker !== 'all') {
        countEl.textContent = visibleCount + ' / ' + turns.length;
      } else {
        countEl.textContent = turns.length + (lang === 'es' ? ' turnos' : ' turns');
      }
    }
  }

  langButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      setLang(btn.getAttribute('data-set-lang'));
    });
  });

  if (themeBtn) {
    try {
      var savedTheme = localStorage.getItem('talezo_archive_theme');
      if (savedTheme === 'light' || savedTheme === 'dark') {
        root.setAttribute('data-theme', savedTheme);
      }
    } catch (e) {}
    updateThemeButton();
    themeBtn.addEventListener('click', function () {
      var next = currentTheme() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('talezo_archive_theme', next); } catch (e) {}
      updateThemeButton();
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      activeSpeaker = chip.getAttribute('data-speaker-chip') || 'all';
      chips.forEach(function (c) {
        c.setAttribute('aria-pressed', c === chip ? 'true' : 'false');
      });
      applyFilter();
    });
  });

  if (searchInput) {
    searchInput.addEventListener('input', applyFilter);
  }

  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      if (searchInput) searchInput.value = '';
      activeSpeaker = 'all';
      chips.forEach(function (c) {
        c.setAttribute('aria-pressed', c.getAttribute('data-speaker-chip') === 'all' ? 'true' : 'false');
      });
      applyFilter();
    });
  }

  // Always default to English unless visitor explicitly toggled previously.
  var initialLang = 'en';
  try {
    var savedLang = localStorage.getItem('talezo_archive_lang');
    if (savedLang === 'en' || savedLang === 'es') initialLang = savedLang;
  } catch (e) {}
  setLang(initialLang);
})();
""".strip()


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _render_topbar(index_href: str | None) -> str:
    if index_href:
        left = (
            f'<a class="back-link" href="{_esc(index_href)}">'
            f'<span aria-hidden="true">&larr;</span>'
            f'<span class="lang-en">All days</span>'
            f'<span class="lang-es">Todos los d&iacute;as</span>'
            f"</a>"
        )
    else:
        left = '<span class="topbar-kicker">Talezo Archive</span>'

    return f"""
    <nav class="topbar" aria-label="Archive controls">
      <div class="topbar-left">{left}</div>
      <div class="controls-right">
        <div class="lang-switch" role="group" aria-label="Language">
          <button type="button" class="lang-btn" data-set-lang="en" aria-pressed="true">English</button>
          <button type="button" class="lang-btn" data-set-lang="es" aria-pressed="false">Espa&ntilde;ol</button>
        </div>
        <button type="button" id="theme-toggle" class="theme-btn" aria-label="Toggle color theme">&#9789;</button>
      </div>
    </nav>
    """.strip()


def _render_turn_html(turn: ArchiveTurn) -> str:
    time_str = format_elapsed(turn.t)
    recipient_html = (
        f'<span class="recipient">&rarr; {_esc(turn.recipient)}</span>'
        if turn.recipient
        else ""
    )

    tr_parts: list[str] = []
    if turn.translation_en:
        tr_parts.append(f'<p class="translation lang-en">{_esc(turn.translation_en)}</p>')
    if turn.translation_es:
        tr_parts.append(f'<p class="translation lang-es">{_esc(turn.translation_es)}</p>')
    translation_html = "\n".join(tr_parts)

    gloss_html = ""
    if turn.gloss_en or turn.gloss_es:
        gloss_en_text = turn.gloss_en or turn.gloss_es
        gloss_es_text = turn.gloss_es or turn.gloss_en
        gloss_html = (
            '<details class="gloss-details">'
            '<summary class="gloss-summary">'
            '<span class="lang-en">Word gloss</span>'
            '<span class="lang-es">Glosa palabra por palabra</span>'
            "</summary>"
            '<div class="gloss-body">'
            f'<span class="lang-en">{_esc(gloss_en_text)}</span>'
            f'<span class="lang-es">{_esc(gloss_es_text)}</span>'
            "</div>"
            "</details>"
        )

    search_blob = " ".join(
        part
        for part in (
            turn.speaker,
            turn.recipient,
            turn.original,
            turn.translation_en,
            turn.translation_es,
            turn.gloss_en,
            turn.gloss_es,
        )
        if part
    ).lower()

    return (
        f'<article class="turn" data-speaker="{_esc(turn.speaker.lower())}" '
        f'data-search="{_esc(search_blob)}">\n'
        f'  <header class="turn-head">\n'
        f'    <div class="speaker-wrap">\n'
        f'      <span class="speaker">{_esc(turn.speaker)}</span>\n'
        f"      {recipient_html}\n"
        f"    </div>\n"
        f'    <time class="timestamp">{_esc(time_str)}</time>\n'
        f"  </header>\n"
        f'  <p class="talezo-line">{_esc(turn.original)}</p>\n'
        f"  {translation_html}\n"
        f"  {gloss_html}\n"
        f"</article>"
    )


def _render_silence_html(event: SilenceEvent) -> str:
    time_str = format_elapsed(event.t)
    name = _esc(event.sculpture)
    return (
        f'<div class="silence-divider" role="separator" data-sculpture="{_esc(event.sculpture.lower())}">\n'
        f'  <span class="silence-text lang-en">&mdash; {name} went silent &middot; {_esc(time_str)} &mdash;</span>\n'
        f'  <span class="silence-text lang-es">&mdash; {name} guard&oacute; silencio &middot; {_esc(time_str)} &mdash;</span>\n'
        f"</div>"
    )


def _render_day_end_html(event: DayEndEvent) -> str:
    time_str = format_elapsed(event.t)
    return (
        f'<div class="day-end-divider" role="separator">\n'
        f'  <span class="silence-text lang-en">&mdash; end of day &middot; {_esc(time_str)} &mdash;</span>\n'
        f'  <span class="silence-text lang-es">&mdash; fin del d&iacute;a &middot; {_esc(time_str)} &mdash;</span>\n'
        f"</div>"
    )


def render_day_html(
    session: SessionArchive,
    *,
    index_href: str | None = "/",
    standalone: bool = False,
) -> str:
    """Render a complete, gallery-grade HTML page for a single finished day."""
    date_en, date_es = session.date_labels()
    duration_str = format_elapsed(session.duration_s)
    sculpture_count = len(session.sculptures)

    chips_html = [
        '<button type="button" class="chip" data-speaker-chip="all" aria-pressed="true">'
        '<span class="lang-en">All voices</span>'
        '<span class="lang-es">Todas las voces</span>'
        "</button>"
    ]
    for name in session.sculptures:
        chips_html.append(
            f'<button type="button" class="chip" data-speaker-chip="{_esc(name.lower())}" '
            f'aria-pressed="false">{_esc(name)}</button>'
        )

    stream_parts: list[str] = []
    for entry in session.entries:
        if isinstance(entry, ArchiveTurn):
            stream_parts.append(_render_turn_html(entry))
        elif isinstance(entry, SilenceEvent):
            stream_parts.append(_render_silence_html(entry))
        elif isinstance(entry, DayEndEvent):
            stream_parts.append(_render_day_end_html(entry))

    topbar = _render_topbar(None if standalone else index_href)

    return f"""<!DOCTYPE html>
<html lang="en" data-lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>After the Last Voice &mdash; Talezo Archive ({_esc(date_en)})</title>
  <style>{_BASE_CSS}</style>
</head>
<body>
  <main class="page">
    {topbar}

    <header class="masthead">
      <h1 class="title">
        After the Last Voice
        <span class="subtitle">Talezo Archive</span>
      </h1>
      <div class="meta-line">
        <span class="meta-date lang-en">{_esc(date_en)}</span>
        <span class="meta-date lang-es">{_esc(date_es)}</span>
        <span class="meta-dot" aria-hidden="true">&middot;</span>
        <span class="lang-en">{sculpture_count} voices &middot; {session.turn_count} turns &middot; {duration_str}</span>
        <span class="lang-es">{sculpture_count} voces &middot; {session.turn_count} turnos &middot; {duration_str}</span>
      </div>
      <p class="archival-note lang-en">
        A written record of one completed day in which the sculptures spoke in Talezo and fell silent one by one until a single voice remained.
      </p>
      <p class="archival-note lang-es">
        Registro escrito de una jornada concluida en la que las esculturas conversaron en talezo y guardaron silencio una a una hasta quedar una sola voz.
      </p>
    </header>

    <section class="filter-bar" aria-label="Filter transcript">
      <div class="search-row">
        <input
          id="search-input"
          class="search-input"
          type="search"
          autocomplete="off"
          spellcheck="false"
          placeholder="Search Talezo or translation\u2026"
          data-placeholder-en="Search Talezo or translation\u2026"
          data-placeholder-es="Buscar en talezo o traducci\u00f3n\u2026"
          aria-label="Search transcript"
        >
        <span id="search-count" class="search-count">{session.turn_count} turns</span>
        <button type="button" id="clear-search" class="clear-btn">
          <span class="lang-en">Clear</span>
          <span class="lang-es">Limpiar</span>
        </button>
      </div>
      <div class="chips" role="group" aria-label="Filter by sculpture">
        {"".join(chips_html)}
      </div>
    </section>

    <section class="transcript" aria-label="Transcript">
      {"".join(stream_parts)}
    </section>

    <p id="empty-state" class="empty-state">
      <span class="lang-en">No passages match this filter.</span>
      <span class="lang-es">Ning&uacute;n pasaje coincide con este filtro.</span>
    </p>

    <footer class="colophon">
      <span class="lang-en">After the Last Voice &mdash; Sound exists only live in the room.</span>
      <span class="lang-es">After the Last Voice &mdash; El sonido existe &uacute;nicamente en vivo en la sala.</span>
    </footer>
  </main>
  <script>{_CLIENT_JS}</script>
</body>
</html>
"""


def render_index_html(sessions: list[SessionArchive]) -> str:
    """Render the museum-catalogue index listing finished archived days."""
    cards: list[str] = []
    for session in sessions:
        date_en, date_es = session.date_labels()
        duration_str = format_elapsed(session.duration_s)
        href = f"/day/{_esc(session.session_id)}"
        cards.append(
            f'<a class="day-card" href="{href}">\n'
            f"  <div>\n"
            f'    <span class="day-card-title lang-en">{_esc(date_en)}</span>\n'
            f'    <span class="day-card-title lang-es">{_esc(date_es)}</span>\n'
            f'    <span class="day-card-meta lang-en">{len(session.sculptures)} voices &middot; {session.turn_count} turns &middot; {duration_str}</span>\n'
            f'    <span class="day-card-meta lang-es">{len(session.sculptures)} voces &middot; {session.turn_count} turnos &middot; {duration_str}</span>\n'
            f"  </div>\n"
            f'  <span class="day-card-arrow" aria-hidden="true">&rarr;</span>\n'
            f"</a>"
        )

    if cards:
        body_section = f'<section class="day-list" aria-label="Archived days">{"".join(cards)}</section>'
    else:
        body_section = (
            '<p class="empty-state visible">'
            '<span class="lang-en">No completed days have been archived yet.</span>'
            '<span class="lang-es">A&uacute;n no se ha archivado ninguna jornada concluida.</span>'
            "</p>"
        )

    return f"""<!DOCTYPE html>
<html lang="en" data-lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>After the Last Voice &mdash; Talezo Archive</title>
  <style>{_BASE_CSS}</style>
</head>
<body>
  <main class="page">
    {_render_topbar(None)}

    <header class="masthead">
      <h1 class="title">
        After the Last Voice
        <span class="subtitle">Talezo Archive</span>
      </h1>
      <p class="archival-note lang-en" style="margin-top: 1rem;">
        Past completed days from the gallery, preserved in text and translation after the room falls quiet.
      </p>
      <p class="archival-note lang-es" style="margin-top: 1rem;">
        Jornadas concluidas en la sala, preservadas en texto y traducci&oacute;n una vez que el espacio queda en silencio.
      </p>
    </header>

    {body_section}

    <footer class="colophon">
      <span class="lang-en">After the Last Voice &mdash; Sound exists only live in the room.</span>
      <span class="lang-es">After the Last Voice &mdash; El sonido existe &uacute;nicamente en vivo en la sala.</span>
    </footer>
  </main>
  <script>{_CLIENT_JS}</script>
</body>
</html>
"""


def export_static_html(
    session_dir: Path,
    output_path: Path,
    *,
    include_untranslated: bool = False,
) -> Path:
    """Generate a standalone static HTML archive page for a finished day."""
    session = load_session(session_dir, include_untranslated=include_untranslated)
    rendered = render_day_html(session, index_href=None, standalone=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    return output_path


# ---------------------------------------------------------------------------
# Read-only HTTP Server (stdlib ThreadingHTTPServer, default port 8766)
# ---------------------------------------------------------------------------


def _make_handler(root: Path) -> type[BaseHTTPRequestHandler]:
    class PublicArchiveHandler(BaseHTTPRequestHandler):
        server_version = "TalezoArchive/1.0"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_bytes(
            self,
            payload: bytes,
            content_type: str,
            status: HTTPStatus = HTTPStatus.OK,
            *,
            head_only: bool = False,
        ) -> None:
            self.send_response(int(status))
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            if not head_only:
                self.wfile.write(payload)

        def _handle_read(self, *, head_only: bool) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"

            if path == "/":
                sessions = discover_finished_sessions(root)
                body = render_index_html(sessions).encode("utf-8")
                self._send_bytes(body, "text/html; charset=utf-8", head_only=head_only)
                return

            if path == "/api/days":
                sessions = discover_finished_sessions(root)
                payload = json.dumps(
                    {"days": [s.to_summary_dict() for s in sessions]},
                    ensure_ascii=False,
                ).encode("utf-8")
                self._send_bytes(payload, "application/json; charset=utf-8", head_only=head_only)
                return

            if path.startswith("/day/"):
                session_id = unquote(path[len("/day/") :])
                session_dir = _find_session_dir(root, session_id)
                if session_dir is None:
                    self._send_bytes(
                        b"Not found",
                        "text/plain; charset=utf-8",
                        HTTPStatus.NOT_FOUND,
                        head_only=head_only,
                    )
                    return
                session = load_session(session_dir)
                body = render_day_html(session, index_href="/").encode("utf-8")
                self._send_bytes(body, "text/html; charset=utf-8", head_only=head_only)
                return

            if path.startswith("/api/days/"):
                session_id = unquote(path[len("/api/days/") :])
                session_dir = _find_session_dir(root, session_id)
                if session_dir is None:
                    self._send_bytes(
                        b'{"error": "not_found"}',
                        "application/json; charset=utf-8",
                        HTTPStatus.NOT_FOUND,
                        head_only=head_only,
                    )
                    return
                session = load_session(session_dir)
                payload = json.dumps(session.to_public_dict(), ensure_ascii=False).encode("utf-8")
                self._send_bytes(payload, "application/json; charset=utf-8", head_only=head_only)
                return

            self._send_bytes(
                b"Not found",
                "text/plain; charset=utf-8",
                HTTPStatus.NOT_FOUND,
                head_only=head_only,
            )

        def do_GET(self) -> None:
            self._handle_read(head_only=False)

        def do_HEAD(self) -> None:
            self._handle_read(head_only=True)

        def _reject_write(self) -> None:
            self._send_bytes(
                b"Read-only archive",
                "text/plain; charset=utf-8",
                HTTPStatus.METHOD_NOT_ALLOWED,
            )

        do_POST = _reject_write
        do_PUT = _reject_write
        do_PATCH = _reject_write
        do_DELETE = _reject_write

    return PublicArchiveHandler


def create_server(
    root: Path,
    *,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> ThreadingHTTPServer:
    """Create a read-only ``ThreadingHTTPServer`` serving finished days on ``port``."""
    handler = _make_handler(Path(root).resolve())
    return ThreadingHTTPServer((host, port), handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only audience QR archive server for After the Last Voice.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
        help="Root directory containing sessions/*/archive.jsonl or jornadas/*/archivo.jsonl.",
    )
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Bind address (default: {DEFAULT_HOST}).")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port (default: {DEFAULT_PORT}).")
    parser.add_argument(
        "--export-static",
        type=Path,
        default=None,
        help="Export a single session directory to a standalone HTML file instead of starting the server.",
    )
    parser.add_argument(
        "--session",
        type=Path,
        default=None,
        help="Session directory to export when --export-static is set.",
    )
    parser.add_argument(
        "--include-untranslated",
        action="store_true",
        help="When exporting, also include untranslated turns from diario.jsonl / journal.jsonl.",
    )
    args = parser.parse_args(argv)

    if args.export_static is not None:
        if args.session is None:
            parser.error("--session is required with --export-static")
        out = export_static_html(
            args.session,
            args.export_static,
            include_untranslated=args.include_untranslated,
        )
        print(f"Exported static archive page to {out}")
        return 0

    server = create_server(args.root, host=args.host, port=args.port)
    print(f"After the Last Voice — Talezo Archive serving at http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
