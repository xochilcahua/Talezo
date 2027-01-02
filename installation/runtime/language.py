"""Talezo v1.0 linguistic layer: validation, Path 1 Spoken Mode, echo gates, and G2P."""
from __future__ import annotations

import collections
import csv
import difflib
import functools
import importlib.util
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

# Resolve frozen talezo/ v1.0 paths relative to installation/runtime/language.py (zero edits to talezo/).
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_TALEZO_EVAL_DIR = _REPO_ROOT / "talezo" / "evaluation"
_TALEZO_LANG_DIR = _REPO_ROOT / "talezo" / "language"


def _load_frozen_module(module_name: str, file_path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load frozen Talezo module: {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


validator = _load_frozen_module("_talezo_v1_validator", _TALEZO_EVAL_DIR / "validator.py")
audit = _load_frozen_module("_talezo_v1_audit", _TALEZO_EVAL_DIR / "audit_suite.py")

LANGUAGE_NAME = "Talezo v1.0"

# Prompt constants
ROOM_SYSTEM_PROMPT = (
    "You speak Talezo v1.0. Respond naturally in Talezo v1.0 (genre: dialogue, register: relaxed). "
    "Use lowercase ASCII only."
)
TALEZO_SYSTEM_PROMPT = (
    "You speak Talezo v1.0 (genre: dialogue, register: relaxed). "
    "Respond with one grammatical Talezo v1.0 turn in 1st person (bileti). "
    "Use lowercase ASCII only."
)
TALEZO_SYSTEM_PROMPT_V1 = (
    "Respond with one natural grammatical Talezo v1.0 turn. "
    "Speak in 1st person (bileti) to your listener (lufopi). "
    "Never narrate yourself in 3rd person."
)
ROOM_HEADERS = ("Speaker", "Memory", "Told", "Profile")

# Valid Talezo v1.0 templates (verified against validator.py)
CUT_OFF_MARKER = "biletiga renoyupa laruyono ka."
ABSENCE_TEMPLATE = "gizoro {0}ga biletini lohoshano fevese; vozufi {0}ga shoheme lohoshako shoheme ka."
PEER_TURN0_CONTEXT = "vozufi biletiga {1}ni sahovude chegepoko ka."
DEFAULT_DIARY_TEMPLATE = "biletiga {0}pa gowibapa chularoko ka."
CONTEXT_TURNS = 6
TALEZO_SAMPLING = {"top_p": 0.92, "top_k": 50, "min_p": 0.05}
RELATION_QUESTIONS = ("lufopiga {0}pa chularoko ma.", "lufopiga {0}pa chupozako ma.")

LEXICON: dict[str, dict[str, Any]] = validator.load_lexicon()
_MULTILINGUAL_CSV = _TALEZO_LANG_DIR / "talezo_dictionary_v1_0_multilingual_6lang.csv"
with _MULTILINGUAL_CSV.open(encoding="utf-8") as _csv_file:
    GLOSSES: dict[str, dict[str, str]] = {
        row["word"]: {"es": row["gloss_es"], "en": row["gloss_en"]}
        for row in csv.DictReader(_csv_file)
    }

ROLE_PATTERN = "(?:ga|pa|ni|de)"
SYLLABLES_PER_SECOND = 4.9  # Spec 2.4 including pauses
MAX_WORDS = 60

# Phonotactics and G2P tables
_CV_SYLLABLE = r"(?:ch|sh|[pbtdkgmnfvszhlryw])[aeiou]"
_CV_RE = re.compile(_CV_SYLLABLE)
_LEGAL_VERB_COINAGE_RE = re.compile(rf"^(?:{_CV_SYLLABLE}){{2,4}}(?:ko|no|ki|ro|ri)$")
_LEGAL_NOUN_COINAGE_RE = re.compile(rf"^(?:{_CV_SYLLABLE}){{2,4}}(?:ga|pa|ni|de)$")
_LEGAL_BARE_COINAGE_RE = re.compile(rf"^(?:{_CV_SYLLABLE}){{2,4}}$")

_VERB_ROOTS = [root for root, info in LEXICON.items() if info["type"] == "V"]
_NOUN_ROOTS = [root for root, info in LEXICON.items() if info["type"] == "N"]
_ATTESTED_VERBS = frozenset({"wochu"})  # Attested sculpture coinage (mira -> wihe)
_CLOSED_CLASS: frozenset[str] = (
    validator.ROLES
    | validator.EVIDS
    | validator.PARTS
    | validator.CLAUSE_END_MARKERS
    | validator.COMP_MODS
    | validator.QUESTION_WORDS
    | validator.CONFIDENCE_MARKERS
    | {validator.RELATIVE_MARKER}
    | {w for interj in validator.INTERJS for w in re.findall(r"[a-z]+", interj)}
)

SUF_IPA = {
    "ga": "\u0261a", "pa": "pa", "ni": "ni", "de": "de",
    "ko": "ko", "no": "no", "ki": "ki", "ro": "ro", "ri": "ri",
}
PART_IPA = {
    "ka": "k\u02c8a", "da": "d\u02c8a", "wa": "w\u02c8a",
    "ma": "m\u02c8a", "ya": "j\u02c8a", "shi": "\u0283\u02c8i",
}

STANCE_ROOTS = {"chupoza": 1, "chularo": 1, "fushelu": 1, "lofiwe": -1}

GLOSS_MARKERS = {
    "en": {
        "ga": "who", "pa": "what", "ni": "to whom", "de": "where/with",
        "ko": "I see it", "no": "I remember it", "ki": "I was told",
        "ro": "known", "ri": "I infer it", "ka": "asserts",
        "da": "shared ground", "shi": "in conflict", "wa": "your view",
        "ma": "question", "ya": "requests", "nomaki": "understood",
    },
    "es": {
        "ga": "quien", "pa": "que", "ni": "a quien", "de": "donde/con",
        "ko": "lo veo", "no": "lo recuerdo", "ki": "me lo dijeron",
        "ro": "es sabido", "ri": "lo deduzco", "ka": "afirma",
        "da": "comun acuerdo", "shi": "en conflicto", "wa": "segun tu",
        "ma": "pregunta", "ya": "pide", "nomaki": "entendido",
    },
}


def _has_forbidden_cv_syllable(word: str) -> bool:
    syllables = _CV_RE.findall(word)
    if "".join(syllables) != word:
        return True
    return any(s in ("yi", "wu") for s in syllables)


def split_sentences(text: str) -> list[str]:
    """Split a multi-sentence Talezo turn into individual sentences on '.'."""
    if not isinstance(text, str) or len(text) > 12000:
        raise ValueError("Turn exceeds maximum length")
    stripped = text.strip()
    if not stripped:
        return []
    if stripped.startswith("zuchema;"):
        return [stripped]
    result = validator.validate_utterance(stripped, lexicon=LEXICON)
    if result["ok"]:
        return [stripped]
    parts = validator._split_block_utterances(stripped)
    if 2 <= len(parts) <= 64:
        return parts
    # Fallback split on period-space boundary when a sentence contains spoken drift
    raw_parts = [p.strip() for p in re.split(r"(?<=\.)\s+", stripped) if p.strip()]
    if 2 <= len(raw_parts) <= 64 and all(p.endswith(".") for p in raw_parts):
        return raw_parts
    return [stripped]


def is_strict_valid(text: str) -> bool:
    """Return True iff every sentence in text passes the frozen Talezo v1.0 validator."""
    sents = split_sentences(text)
    return bool(sents) and all(
        validator.validate_utterance(sent, lexicon=LEXICON)["ok"] for sent in sents
    )


def _is_legal_cv_coinage(word: str) -> str | None:
    """Classify a phonotactically legal CV coinage as 'V', 'N', or 'BARE', or None if illegal.

    Hard-rejects illegal consonant clusters (e.g. 'glasheyeri'), dropped-vowel typos
    (e.g. 'henozpa'), and forbidden syllables ('yi', 'wu').
    """
    if _has_forbidden_cv_syllable(word):
        return None
    if _LEGAL_VERB_COINAGE_RE.fullmatch(word):
        return "V"
    if _LEGAL_NOUN_COINAGE_RE.fullmatch(word):
        return "N"
    if _LEGAL_BARE_COINAGE_RE.fullmatch(word):
        return "BARE"
    return None


def _is_edit1(a: str, b: str) -> bool:
    """Return True iff strings a and b are at Levenshtein distance exactly 1."""
    if a == b:
        return False
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(x != y for x, y in zip(a, b)) == 1
    if la > lb:
        a, b = b, a
    idx = 0
    while idx < len(a) and a[idx] == b[idx]:
        idx += 1
    return a[idx:] == b[idx + 1:]


@functools.lru_cache(maxsize=4000)
def _is_lexicon_typo(stem: str) -> bool:
    """Return True if a 3-syllable unknown stem is within edit distance 1 of any lexicon root."""
    syls = validator._segment_cv_syllables(stem)
    if syls is None or len(syls) != 3:
        return False
    return any(_is_edit1(stem, root) for root in LEXICON)


def _find_unknown_names(text: str, valid_names: set[str]) -> list[str]:
    """Return unknown 2-syllable CVCV name stems (case-suffixed or bare before ','/'.')."""
    unknown: list[str] = []
    for match in re.finditer(r"\b([a-z]+)(ga|pa|ni|de)\b", text):
        full, stem = match.group(0), match.group(1)
        if full in LEXICON or full in _CLOSED_CLASS:
            continue
        if stem not in _CLOSED_CLASS and validator.is_valid_name(stem, LEXICON) and stem not in valid_names:
            unknown.append(stem)
    for match in re.finditer(r"\b([a-z]+)(?=[,.])", text):
        stem = match.group(1)
        if stem in LEXICON or stem in _CLOSED_CLASS:
            continue
        if validator.is_valid_name(stem, LEXICON) and stem not in valid_names:
            unknown.append(stem)
    return unknown


@functools.lru_cache(maxsize=4000)
def normalize_spoken(text: str, reject_typo_drift: bool = True) -> tuple[str, tuple[str, ...]] | None:
    """Path 1 Spoken Talezo normalizer.

    Returns (strict_equivalent_text, tuple_of_drift_tokens) if the turn is valid
    Spoken Talezo (strict v1.0 plus allowed emergent patterns: `shi;` mid-turn
    clause linking, `wochu-` attested verb coinage, and phonotactically legal CV
    blends/coinages that fit strict syntax). Returns None if the turn has real
    phonotactic or syntactic errors (illegal clusters, dropped vowels, missing
    doubled negation, etc.) or 1-edit vowel-slip typos when reject_typo_drift=True.
    """
    if not text or not text.strip():
        return None
    pending: list[tuple[str, tuple[str, ...]]] = [(text.strip(), ())]
    budget = 96
    for _ in range(budget):
        if not pending:
            break
        candidate, drift = pending.pop()
        sents = split_sentences(candidate)
        if not sents:
            return None
        failure = None
        for sent in sents:
            res = validator.validate_utterance(sent, lexicon=LEXICON)
            if not res["ok"]:
                failure = res["reason"]
                break
        if failure is None:
            return candidate, drift
        if len(drift) >= 6:
            continue
        if failure == "bad_clause_linker:shi":
            patched = re.sub(r"\bshi;", "fevese;", candidate, count=1)
            if patched != candidate:
                pending.append((patched, (*drift, "shi;")))
        elif failure.startswith("unknown_word:"):
            word = failure.split(":", 1)[1].rstrip(",.;:")
            if not word or word in drift:
                continue
            kind = _is_legal_cv_coinage(word)
            if kind is None:
                continue
            if reject_typo_drift:
                stem = word[:-2] if kind in ("V", "N") else word
                if _is_lexicon_typo(stem):
                    continue
            if kind == "V":
                suf = word[-2:]
                for root in ("vaguchu", "chularo", "lohosha"):
                    patched = re.sub(rf"\b{re.escape(word)}\b", root + suf, candidate)
                    pending.append((patched, (*drift, word)))
            elif kind == "N":
                suf = word[-2:]
                for root in ("gowiba", "sahovu", "tohinu"):
                    patched = re.sub(rf"\b{re.escape(word)}\b", root + suf, candidate)
                    pending.append((patched, (*drift, word)))
            elif kind == "BARE":
                # Could be a bare CV blend like `showino` (already a hex root in v1.0) or modifier
                for root in ("bezira", "vozufi", "gizoro"):
                    patched = re.sub(rf"\b{re.escape(word)}\b", root, candidate)
                    pending.append((patched, (*drift, word)))
    return None


def detect_drift(text: str, reject_typo_drift: bool = True) -> list[str]:
    """Return the list of Path 1 Spoken Talezo drift items in text (empty if strict v1.0 or invalid)."""
    if is_strict_valid(text):
        return []
    found = normalize_spoken(text, reject_typo_drift=reject_typo_drift)
    return list(found[1]) if found else []


def is_plausible(text: str) -> bool:
    """Check verb-argument semantic plausibility (logged for audit, not hard-rejected)."""
    sents = split_sentences(text)
    return bool(sents) and all(audit.check_plausibility(sent, LEXICON)["ok"] for sent in sents)


def is_echo(text: str, previous: str, threshold: float = 0.8) -> bool:
    """Return True if text is identical to or shares >=80% ordered token overlap with previous."""
    if text == previous:
        return True
    a = re.findall(r"\w+", text)
    b = re.findall(r"\w+", previous)
    if min(len(a), len(b)) < 5:
        return False
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= threshold


def content_roots(text: str) -> list[str]:
    """Extract content roots (excluding function words, role suffixes, evidentials, particles)."""
    roots: list[str] = []
    for word in re.findall(r"[a-z]+", text):
        root = word if word in LEXICON else word[:-2]
        if root in LEXICON and LEXICON[root]["type"] != "F":
            roots.append(root)
    return roots


def ideas(
    text: str,
    names: Iterable[str],
    root_fn: Callable[[str], list[str]] = content_roots,
) -> frozenset[frozenset[str]]:
    """Clause-level content idea sets independent of evidential or mood markers."""
    return _ideas_cached(text, tuple(names), root_fn)


@functools.lru_cache(maxsize=20000)
def _ideas_cached(
    text: str,
    names: tuple[str, ...],
    root_fn: Callable[[str], list[str]],
) -> frozenset[frozenset[str]]:
    result: set[frozenset[str]] = set()
    skip = {"bileti", "lufopi", "demaga", *names}
    for clause in re.split(r"[.;!?]", text):
        spoken = {r for r in root_fn(clause) if r not in skip}
        if spoken:
            mentioned = {n for n in names if re.search(rf"\b{re.escape(n)}(?!ga)", clause.lower())}
            result.add(frozenset(spoken | mentioned))
    return frozenset(result)


def is_stale(
    text: str,
    recent: Iterable[str],
    names: Iterable[str],
    root_fn: Callable[[str], list[str]] = content_roots,
) -> bool:
    """Return True only if ALL clause ideas in text already appeared in >=2 recent turns."""
    turn_ideas = ideas(text, names, root_fn)
    if not turn_ideas:
        return False
    counts = collections.Counter(
        idea for prev in recent for idea in ideas(prev, names, root_fn)
    )
    return all(counts[idea] >= 2 for idea in turn_ideas)


def repetition_reasons(
    text: str,
    recent: Iterable[str],
    names: Iterable[str],
    root_fn: Callable[[str], list[str]] = content_roots,
    max_words: int = MAX_WORDS,
    echo_recent: Iterable[str] | None = None,
    stale_recent: Iterable[str] | None = None,
) -> list[str]:
    """Check length, intra-turn cycling, >80% echo, and stale idea repetition."""
    reasons: list[str] = []
    if len(text.split()) > max_words:
        reasons.append("too_long")
    clauses = [clause.split() for clause in re.split(r"[.;!?]", text)]
    if any(len(c) > 1 and c in clauses[:idx] for idx, c in enumerate(clauses)):
        reasons.append("self_loop")
    recent_list = list(recent)
    echo_list = recent_list if echo_recent is None else list(echo_recent)
    stale_list = recent_list if stale_recent is None else list(stale_recent)
    if any(text == prev for prev in recent_list) or any(is_echo(text, prev) for prev in echo_list):
        reasons.append("echo")
    elif is_stale(text, stale_list, names, root_fn):
        reasons.append("stale")
    return reasons


def reject_reasons(
    text: str,
    speaker: str,
    recent: Iterable[str] = (),
    names: Iterable[str] = (),
    spoken_mode: bool = True,
    finish_reason: str = "stop",
    echo_recent: Iterable[str] | None = None,
    stale_recent: Iterable[str] | None = None,
    valid_names: Iterable[str] | None = None,
    forbid_code_literals: bool = True,
    strict_self_reference: bool = True,
    reject_typo_drift: bool = True,
) -> list[str]:
    """Return list of rejection codes for a candidate turn (empty list means accepted)."""
    reasons: list[str] = []
    if finish_reason != "stop":
        reasons.append("truncated")
    if not text or not text.strip():
        return ["grammar", *reasons]
    if forbid_code_literals and spoken_mode and "`" in text:
        reasons.append("code_literal")
    valid_strict = is_strict_valid(text)
    valid_spoken = (
        (not valid_strict)
        and spoken_mode
        and (normalize_spoken(text, reject_typo_drift=reject_typo_drift) is not None)
    )
    if not (valid_strict or valid_spoken):
        reasons.append("grammar")
    if valid_names is not None and _find_unknown_names(text, set(valid_names)):
        reasons.append("unknown_name")
    # Hard-reject 3rd-person self-narration anywhere in the turn
    self_ref_pat = (
        rf"\b{re.escape(speaker)}(?:ga|pa|ni|de)\b"
        if strict_self_reference
        else rf"\b{re.escape(speaker)}ga\b"
    )
    if re.search(self_ref_pat, text):
        reasons.append("third_person_self")
    # Hard-reject self-quoting (`biletiga ... lohosha... duhisha;`)
    if "duhisha;" in text and re.search(
        r"\bbiletiga\b[^;]*\blohosha", text.split("duhisha;", 1)[0]
    ):
        reasons.append("self_quote")
    # Hard-reject veiled ciphertext in live speech
    if re.search(r"\bredale;", text):
        reasons.append("veiled")
    reasons.extend(
        repetition_reasons(
            text,
            recent,
            names,
            content_roots,
            echo_recent=echo_recent,
            stale_recent=stale_recent,
        )
    )
    if not reasons:
        try:
            phonemes(text, reject_typo_drift=reject_typo_drift)
        except ValueError:
            reasons.append("no_phonemes")
    return reasons


def addressee(text: str, listener: str, names: Iterable[str]) -> str:
    """Infer who the turn addresses from Talezo grammar ('' means the room)."""
    name_set = set(names)
    for target in re.findall(r"\b([a-z]+)ni\b", text):
        if target in name_set:
            return target
    if listener in name_set and re.search(rf"\blufopi{ROLE_PATTERN}\b", text):
        return listener
    return ""


def is_question(text: str) -> bool:
    return bool(re.search(r"\bma\b", text))


def mentions(text: str, name: str) -> bool:
    return bool(re.search(rf"\b{re.escape(name)}{ROLE_PATTERN}\b", text))


def stance(text: str, other: str) -> float:
    """Compute a sculpture's stance toward another from -1.0 to +1.0 using diary wording."""
    votes: list[int] = []
    for clause in re.split(r"[;.]", text):
        if re.search(rf"\b{re.escape(other)}pa\b", clause):
            sign = -1 if "shoheme" in clause else 1
            votes.extend(sign * STANCE_ROOTS[r] for r in content_roots(clause) if r in STANCE_ROOTS)
    return sum(votes) / len(votes) if votes else 0.0


def novelty(texts: Sequence[str], previous: Sequence[str], names: Iterable[str]) -> float:
    """Fraction of clause ideas in texts not previously stated today (1.0 = all new)."""
    seen: set[frozenset[str]] = set().union(*(ideas(t, names, content_roots) for t in previous)) if previous else set()
    fresh = 0
    total = 0
    for t in texts:
        mine = ideas(t, names, content_roots)
        fresh += len(mine - seen)
        total += len(mine)
        seen |= mine
    return fresh / total if total else 1.0


def gloss(text: str, lang: str = "en") -> str:
    """Word-by-word dictionary gloss preserving Talezo word order and markers."""
    markers = GLOSS_MARKERS.get(lang, GLOSS_MARKERS["en"])

    def _replace(match: re.Match[str]) -> str:
        form = match.group(0)
        root = form if form in LEXICON else form[:-2]
        if root in GLOSSES:
            sense = re.split(r" / |, | \(", GLOSSES[root][lang])[0]
            return sense if root == form else f"{sense}[{markers.get(form[-2:], form[-2:])}]"
        if form in markers:
            return f"[{markers[form]}]"
        if form[-2:] in ("ga", "pa", "ni", "de"):
            return root.capitalize() + f"[{markers[form[-2:]]}]"
        return form

    return re.sub(r"[a-z]+", _replace, text)


def estimated_duration(text: str, speed: float = 1.0) -> float:
    """Estimate spoken audio duration in seconds from vowel/syllable count."""
    return max(0.6, len(re.findall(r"[aeiou]", text)) / SYLLABLES_PER_SECOND / speed)


# --- Direct Talezo G2P (fail-closed IPA) ---

def _cv_ipa(surface: str) -> str:
    return surface.replace("ch", "\u02a7").replace("sh", "\u0283").replace("g", "\u0261").replace("y", "j")


def stress_cv(word: str) -> str:
    """Convert a legal CV stem into penultimate-stressed IPA."""
    syllables = _CV_RE.findall(word)
    if "".join(syllables) != word or len(syllables) < 2 or any(s in ("yi", "wu") for s in syllables):
        raise ValueError(f"No phonemic mapping for word: {word}")
    target = len(syllables) - 2
    out: list[str] = []
    for idx, syl in enumerate(syllables):
        phon = _cv_ipa(syl)
        out.append(phon[:-1] + "\u02c8" + phon[-1] if idx == target else phon)
    return "".join(out)


def _expand_compact_surface(text: str) -> str:
    res = validator.validate_utterance(text, lexicon=LEXICON)
    if not res["ok"]:
        raise ValueError(f"Strict validator rejected utterance: {res['reason']}")
    if res.get("is_veiled") or not res.get("is_compact"):
        return text
    surface = re.sub(r"^zuchema[; ]+", "", text)
    for clause in res["clauses"]:
        tokens = clause.get("tokens", [])
        for tok, role in zip(tokens, clause.get("effective_roles", [])):
            if tok.get("class") == "M_BARE" and role in SUF_IPA:
                root = tok["stem"]
                surface, count = re.subn(
                    r"(?<![a-z])" + re.escape(root) + r"(?![a-z])",
                    root + role,
                    surface,
                    count=1,
                )
                if count != 1:
                    raise ValueError(f"Ambiguous compact expansion for {root}")
        if clause.get("negated"):
            span = clause.get("pred_span")
            pred = tokens[span[0]]["stem"] if span else None
            if pred:
                surface = re.sub(
                    r"(?<![a-z])shoheme\s+" + re.escape(pred) + r"(?![a-z])(?!(?:\s+shoheme)(?![a-z]))",
                    f"shoheme {pred} shoheme",
                    surface,
                    count=1,
                )
    return surface


def _strict_phonemes(text: str) -> str:
    parts = split_sentences(text)
    if len(parts) > 1:
        return " ".join(_strict_phonemes(p) for p in parts)
    expanded = _expand_compact_surface(text)
    rootmap = {k: r["ipa_stressed"] for k, r in LEXICON.items() if r.get("ipa_stressed")}

    def _code_literal(match: re.Match[str]) -> str:
        code_str, suffix = match.groups()
        if not re.fullmatch(r"[A-Z0-9]+", code_str):
            raise ValueError("Unsupported characters in backtick code literal for audio")
        symbols = [
            validator.PHONETIC_ALPHABET_26[ch] if ch.isalpha() else validator.HEX_DIGITS_16[int(ch)]
            for ch in code_str
        ]
        return " ".join(symbols[:-1] + [symbols[-1] + suffix])

    expanded = re.sub(r"`([A-Za-z0-9._:/-]+)`(ga|pa|ni|de)", _code_literal, expanded)
    if not re.fullmatch(r"[a-z ,.;:]+", expanded):
        raise ValueError(f"Unsupported characters for audio channel: {expanded}")

    def _emit(match: re.Match[str]) -> str:
        word = match.group(0)
        if word in PART_IPA:
            return PART_IPA[word]
        if word in rootmap:
            return rootmap[word]
        if len(word) > 2 and word[-2:] in SUF_IPA:
            root = word[:-2]
            if root in rootmap:
                return rootmap[root] + SUF_IPA[word[-2:]]
            if validator.is_valid_name(root, LEXICON):
                return stress_cv(root) + SUF_IPA[word[-2:]]
        if validator.is_valid_name(word, LEXICON):
            return stress_cv(word)
        raise ValueError(f"Root without IPA mapping: {word}")

    return re.sub(r"[a-z]+", _emit, expanded)


def phonemes(text: str, max_words: int | None = None, reject_typo_drift: bool = True) -> str:
    """Return IPA phonemes for a Talezo turn (or its first max_words words if cut off)."""
    variant = None if is_strict_valid(text) else normalize_spoken(text, reject_typo_drift=reject_typo_drift)
    full_ipa = _strict_phonemes(variant[0] if variant else text)
    if variant:
        drift_sounds: dict[str, str] = {"shi;": PART_IPA["shi"] + ";"}
        for token in variant[1]:
            if token == "shi;":
                continue
            if len(token) > 2 and token[-2:] in SUF_IPA:
                drift_sounds[token] = stress_cv(token[:-2]) + SUF_IPA[token[-2:]]
            else:
                drift_sounds[token] = stress_cv(token)
        spoken_tokens = [re.match(r"[a-z]+;?", w).group(0) for w in text.split()]
        ipa_tokens = full_ipa.split()
        if len(spoken_tokens) == len(ipa_tokens):
            rebuilt = []
            for tok, ipa in zip(spoken_tokens, ipa_tokens):
                if tok in drift_sounds:
                    rebuilt.append(drift_sounds[tok])
                elif tok.endswith(";") and tok[:-1] in drift_sounds:
                    rebuilt.append(drift_sounds[tok[:-1]] + ";")
                else:
                    rebuilt.append(ipa)
            full_ipa = " ".join(rebuilt)
    if max_words is None:
        return full_ipa
    return " ".join(full_ipa.split()[:max_words])


# --- Deterministic evidential shifts for memory compaction ---

def _shift_evidential(sentence: str, evidential: str) -> str | None:
    """Rewrite a single declarative Talezo sentence to another evidential (-no or -ki)."""
    analysis = validator.validate_utterance(sentence, lexicon=LEXICON)
    if not analysis["ok"]:
        norm = normalize_spoken(sentence)
        if norm is None:
            return None
        sentence = norm[0]
        analysis = validator.validate_utterance(sentence, lexicon=LEXICON)
    if (
        not analysis["ok"]
        or "duhisha" in sentence
        or analysis.get("final_particle") not in ("ka", "da", "shi")
    ):
        return None
    verbs = {
        clause["tokens"][i]["word"]
        for clause in analysis["clauses"]
        if clause.get("pred_span")
        for i in range(clause["pred_span"][0], clause["pred_span"][1] + 1)
    }
    shifted = re.sub(
        r"[a-z]+",
        lambda m: (
            m.group(0)[:-2] + evidential
            if m.group(0) in verbs and m.group(0)[-2:] in ("ko", "no", "ro", "ri", "ki")
            else m.group(0)
        ),
        sentence,
    )
    return re.sub(r"\b(?:da|shi)\.$", "ka.", shifted)


def _join_valid(sentences: list[str]) -> str | None:
    kept = [s for s in sentences if s and is_strict_valid(s)]
    return " ".join(kept) if kept else None


def as_heard(text: str, speaker: str, target: str, listener_self: str) -> str | None:
    """Convert another sculpture's statement into a hearsay (-ki) memory for listener_self."""
    you_ref = "bileti" if target == listener_self else target
    remembered: list[str] = []
    for sent in split_sentences(text):
        shifted = _shift_evidential(sent, "ki")
        if shifted is None or (not you_ref and re.search(rf"\blufopi{ROLE_PATTERN}\b", shifted)):
            continue
        shifted = re.sub(rf"\bbileti({ROLE_PATTERN})\b", rf"{speaker}\1", shifted)
        shifted = re.sub(rf"\blufopi({ROLE_PATTERN})\b", rf"{you_ref}\1", shifted)
        remembered.append(shifted)
    return _join_valid(remembered)


def as_own_memory(text: str, target: str) -> str | None:
    """Convert a sculpture's own statement into a personal memory (-no)."""
    remembered: list[str] = []
    for sent in split_sentences(text):
        shifted = _shift_evidential(sent, "no")
        if shifted is None or (not target and re.search(rf"\blufopi{ROLE_PATTERN}\b", shifted)):
            continue
        shifted = re.sub(rf"\blufopi({ROLE_PATTERN})\b", rf"{target}\1", shifted)
        remembered.append(shifted)
    return _join_valid(remembered)
