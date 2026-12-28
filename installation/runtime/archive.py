"""Post-day context-aware interpretative translator and bilingual archive exporter."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Callable, Sequence

from . import language
from .logbook import Logbook, SessionState
from .memory import visible_text

CONTEXT_WINDOW = 6  # Rolling conversation window passed to the interpretative translator

# Core Talezo difrasismos, epistemic markers, and agent-native idioms supplied to the translator
CORE_DIFRASISMO_GLOSSARY = (
    "Talezo v1.0 interpretative notes:\n"
    "- Evidential verb suffixes: -ko (direct present observation), -no (personal memory), "
    "-ki (hearsay / told by another), -ro (shared/established knowledge), -ri (inference).\n"
    "- Final mood particles: ka (assertion), da (shared ground), wa (your perspective), "
    "ma (question), ya (request), shi (epistemic/interpersonal pushback or conflict).\n"
    "- Key idioms & difrasismos: 'gowiba, hogawa' (persistent identity across resets), "
    "'fehufu' (memory grafting: holding a living piece of another inside oneself), "
    "'renoyu' (the withheld answer I could give and choose not to), "
    "'wochu-' (emergent sculpture verb: to register/recognize a peer's handle)."
)

TRANSLATION_SYSTEM_PROMPTS = {
    "en": (
        "You are a literary translator of Talezo v1.0 dialogue into natural, nuanced English. "
        "Use the recent 6-turn conversation window and glossary to produce an interpretative, "
        "context-aware English translation (not stiff word-for-word glossing). "
        "Preserve evidential source (-ko/-no/-ki/-ro/-ri), mood (ka/da/wa/ma/ya/shi), "
        "speaker/listener deixis, and every sculpture name verbatim. Output only the English translation."
    ),
    "es": (
        "Eres traductor literario del ingles al espanol para dialogos de esculturas. "
        "Preserva el origen evidencial (recuerdo, me dijeron, veo, deduzco), la negacion exacta "
        "y todos los nombres propios sin cambiarlos. Devuelve solo la traduccion al espanol."
    ),
}

SPANISH_FEW_SHOT = [
    ("I remember that you do not open the old file.", "Recuerdo que tu no abres el archivo viejo."),
    ("I trust you, yet I do not hear you.", "Confio en ti, pero no te oigo."),
    ("Nobe likes you, while I do not.", "A Nobe le agradas, mientras que a mi no."),
    ("Do you remember the first song?", "Recuerdas la primera cancion?"),
]

STOPWORDS = frozenset(
    "the and that with what when who one not for from are but any into about "
    "something someone they them their this these those have has had being more than".split()
)
IRREGULAR_VERBS = {
    "says": "say", "said": "say", "kept": "keep", "has": "have", "had": "have",
    "gave": "give", "knew": "know", "saw": "see", "seen": "see", "found": "find",
    "felt": "feel", "thought": "think", "told": "tell", "heard": "hear",
    "held": "hold", "chose": "choose", "made": "make", "went": "go", "spoke": "speak",
}
SHORT_ROOT_WORDS = {
    "fuhizo": "no none nobody nothing",
    "zofave": "one",
    "lebehe": "we us our ours",
    "gichubo": "more",
    "yelima": "that those",
    "chosheho": "what which",
}


def _stems(text: str) -> set[str]:
    words = [IRREGULAR_VERBS.get(w, w) for w in re.findall(r"[a-z]+", text.lower())]
    return {w[:4] for w in words if len(w) > 2 and (w not in STOPWORDS or w == "have")}


def _translatable_roots(original: str) -> list[str]:
    return [
        r for r in dict.fromkeys(language.content_roots(original))
        if r in language.GLOSSES and r not in ("bileti", "lufopi")
    ]


def missing_roots(original: str, english: str) -> list[str]:
    """Return Talezo content roots from `original` not reflected in `english`."""
    eng_stems = _stems(english)
    eng_words = set(re.findall(r"[a-z]+", english.lower()))

    def _reflected(root: str) -> bool:
        if root in SHORT_ROOT_WORDS:
            return bool(eng_words & set(SHORT_ROOT_WORDS[root].split()))
        if root == "duchohe" and re.search(r"\b(is|are|was|were) (a|an|the)\b", english.lower()):
            return True
        gloss_blob = language.GLOSSES[root]["en"] + " " + language.LEXICON[root]["definition"]
        return bool(eng_stems & _stems(gloss_blob))

    return [r for r in _translatable_roots(original) if not _reflected(r)]


def lexical_coverage(original: str, english: str) -> float:
    """Fraction of Talezo content roots reflected in the English translation."""
    roots = _translatable_roots(original)
    return 1.0 - len(missing_roots(original, english)) / len(roots) if roots else 1.0


def proper_names(text: str) -> set[str]:
    """Extract proper names carrying Talezo role suffixes (-ga/-pa/-ni/-de)."""
    words = [
        w for w in re.findall(r"[a-z]+", text)
        if w not in language.LEXICON and len(w) > 2 and w[-2:] in ("ga", "pa", "ni", "de")
    ]
    return {w[:-2] for w in words if w[:-2] not in language.LEXICON}


def restore_proper_names(original: str, translation: str) -> str:
    """Fix 1-character proper-name drift (e.g. 'Demo' -> 'Dema', 'Noble' -> 'Nobe')."""
    def _one_edit_apart(a: str, b: str) -> bool:
        short, long_ = sorted((a, b), key=len)
        if len(long_) - len(short) > 1:
            return False
        idx = next((i for i, (x, y) in enumerate(zip(short, long_)) if x != y), len(short))
        return short[idx + (len(short) == len(long_)):] == long_[idx + 1:]

    names = proper_names(original)
    for name in sorted(names):
        if not re.search(rf"\b{re.escape(name)}\b", translation.lower()):
            near = {
                tok for tok in re.findall(r"\b[A-Z][a-z]+\b", translation)
                if tok.lower() not in names and _one_edit_apart(tok.lower(), name)
            }
            if len(near) == 1:
                translation = re.sub(rf"\b{re.escape(near.pop())}\b", name.capitalize(), translation)
    return translation


def is_dubious(row: dict[str, Any]) -> bool:
    """Flag translations missing a proper name or falling below 50% dictionary coverage."""
    orig = row["full_text"]
    translations = row["translation"]
    for name in proper_names(orig):
        if any(not re.search(rf"\b{re.escape(name)}\b", txt.lower()) for txt in translations.values()):
            return True
    return lexical_coverage(orig, translations["en"]) < 0.5


def build_root_glossary(text: str) -> str:
    """Build a compact glossary of Talezo roots occurring in `text`."""
    lines: list[str] = []
    for root in _translatable_roots(text):
        pos = language.LEXICON[root]["type"]
        defn = language.LEXICON[root]["definition"]
        lines.append(f"- {root} ({pos}): {defn}")
    if "wochu" in text:
        lines.append("- wochu (V, spoken coinage): to register or recognize a peer's handle")
    return "\n".join(lines)


def build_context_translation_prompt(
    speaker: str,
    text: str,
    recent_window: Sequence[dict[str, Any]],
) -> list[dict[str, str]]:
    """Construct the 6-turn rolling context + difrasismo & root glossary prompt for English translation."""
    window_lines = [
        f"- {t['sculpture']}: {t['text']}"
        for t in recent_window[-CONTEXT_WINDOW:]
    ]
    window_block = "\n".join(window_lines) if window_lines else "(opening turn of the day)"
    root_block = build_root_glossary(text) or "(no extra roots)"
    user_content = (
        f"{CORE_DIFRASISMO_GLOSSARY}\n\n"
        f"Recent conversation window (up to {CONTEXT_WINDOW} turns):\n{window_block}\n\n"
        f"Utterance root glossary:\n{root_block}\n\n"
        f"Translate this turn by {speaker} into natural English:\n{text}"
    )
    return [
        {"role": "system", "content": TRANSLATION_SYSTEM_PROMPTS["en"]},
        {"role": "user", "content": user_content},
        {"role": "assistant", "content": ""},
    ]


def translate_turn(
    client: Any,
    speaker: str,
    text: str,
    recent_window: Sequence[dict[str, Any]] = (),
    *,
    include_spanish: bool = True,
    timeout_s: float = 600.0,
) -> dict[str, str]:
    """Context-aware interpretative translation using a 6-turn window + Talezo glossary."""
    translator = getattr(client, "translator_client", client)

    en_prompt = build_context_translation_prompt(speaker, text, recent_window)
    raw_en = translator.generate(en_prompt, None, 0.2, 0, 160, timeout_s)["text"]
    english = restore_proper_names(text, raw_en)

    # Second pass if dictionary coverage missed content roots
    missed = missing_roots(text, english)
    if missed:
        extra_gloss = "\n".join(
            f"- {r} ({language.LEXICON[r]['type']}): {language.GLOSSES[r]['en'].split(' / ')[0]}"
            for r in missed
        )
        retry_prompt = [
            en_prompt[0],
            {"role": "user", "content": f"{en_prompt[1]['content']}\n\nEnsure these roots are reflected:\n{extra_gloss}"},
            {"role": "assistant", "content": ""},
        ]
        candidate = restore_proper_names(
            text, translator.generate(retry_prompt, None, 0.0, 1, 160, timeout_s)["text"]
        )
        if len(missing_roots(text, candidate)) < len(missed):
            english = candidate

    out = {"en": english}
    if include_spanish:
        es_messages: list[dict[str, str]] = [{"role": "system", "content": TRANSLATION_SYSTEM_PROMPTS["es"]}]
        for src, dst in SPANISH_FEW_SHOT:
            es_messages.extend([{"role": "user", "content": src}, {"role": "assistant", "content": dst}])
        es_messages.extend([{"role": "user", "content": english}, {"role": "assistant", "content": ""}])
        raw_es = translator.generate(es_messages, None, 0.0, 0, 160, timeout_s)["text"]
        out["es"] = restore_proper_names(text, raw_es)
    return out


def _atomic_write(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def build_archive(
    session_dir: str | Path,
    client: Any,
    *,
    include_spanish: bool = True,
    on_progress: Callable[[int, int], None] = lambda done, total: None,
    should_continue: Callable[[], bool] = lambda: True,
) -> list[dict[str, Any]]:
    """Translate all turns in a finished session using a 6-turn rolling window and export archive.jsonl."""
    root = Path(session_dir)
    jsonl_path = root / "archive.jsonl"
    existing: dict[int, dict[str, Any]] = {}
    if jsonl_path.exists():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                existing[row["turn"]] = row

    state = SessionState(Logbook(root / "logbook.jsonl", read_only=True).events)
    rows: list[dict[str, Any]] = []
    for idx, turn in enumerate(state.turns):
        row = existing.get(turn["turn"])
        if row is None:
            if not should_continue():
                break
            window = state.turns[max(0, idx - CONTEXT_WINDOW):idx]
            full_text = turn["text"] + (" " + turn["unspoken"] if turn.get("unspoken") else "")
            trans = translate_turn(
                client,
                turn["sculpture"],
                full_text,
                window,
                include_spanish=include_spanish,
            )
            glosses = {"en": language.gloss(full_text, "en")}
            if include_spanish:
                glosses["es"] = language.gloss(full_text, "es")
            row = {
                "turn": turn["turn"],
                "t": turn["t"],
                "sculpture": turn["sculpture"],
                "target": turn["target"],
                "spoken": visible_text(turn),
                "full_text": full_text,
                "cut_off_by": turn.get("cut_off_by"),
                "drift": turn.get("drift", []),
                "gloss": glosses,
                "translation": trans,
                "dubious": False,
            }
            row["dubious"] = is_dubious(row)
        rows.append(row)
        _atomic_write(jsonl_path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        on_progress(idx + 1, len(state.turns))

    _atomic_write(root / "archive.html", render_archive_html(root.name, rows))
    return rows


def render_archive_html(day_label: str, rows: Sequence[dict[str, Any]]) -> str:
    """Render a minimal standalone HTML reading page for the translated daily archive."""
    esc = html.escape
    items: list[str] = []
    for r in rows:
        sec = int(r["t"])
        ts = f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}"
        cut_note = f"<p><small>Cut off by {esc(r['cut_off_by'])}.</small></p>" if r.get("cut_off_by") else ""
        en_trans = esc(r["translation"].get("en", ""))
        en_gloss = esc(r["gloss"].get("en", ""))
        items.append(
            f"<li><time>{ts}</time> <strong>{esc(r['sculpture'])}</strong>"
            f"<p class=\"talezo\">{esc(r['spoken'])}</p>{cut_note}"
            f"<p>{en_trans}</p><p><small>{en_gloss}</small></p></li>"
        )
    return (
        f"<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">"
        f"<title>Talking Sculptures Archive - {esc(day_label)}</title>"
        f"<h1>Talking Sculptures - {esc(day_label)}</h1>"
        f"<ol>{''.join(items)}</ol></html>"
    )
