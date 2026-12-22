"""Receiver-language G2P and documented deterministic mapping into the 25-phoneme space (D09)."""
from functools import lru_cache
from pathlib import Path
import json
import re
import espeakng_loader
import pykakasi
from phonemizer import phonemize
from phonemizer.backend.espeak.wrapper import EspeakWrapper

# Configure bundled espeak-ng once at import
EspeakWrapper.set_library(espeakng_loader.get_library_path())
EspeakWrapper.set_data_path(espeakng_loader.get_data_path())

_KAKASI = pykakasi.kakasi()

# Locked 25-phoneme inventory (D09)
CONSONANTS_20 = [
    "p", "b", "t", "d", "k", "ɡ", "ʧ",
    "m", "n", "ŋ",
    "f", "v", "s", "z", "ʃ", "h",
    "l", "r", "j", "w",
]
VOWELS_5 = ["a", "e", "i", "o", "u"]
PHONEMES_25 = CONSONANTS_20 + VOWELS_5
PHONEME_TO_ID = {p: i for i, p in enumerate(PHONEMES_25)}
ID_TO_PHONEME = {i: p for i, p in enumerate(PHONEMES_25)}

# Verified espeak-ng language codes for the 6 Whisper receiver languages
ESPEAK_LANG_MAP = {
    "en": "en-us",
    "es": "es",
    "fr": "fr-fr",
    "it": "it",
    "ja": "ja",
    "zh": "cmn",
}

# Ordered multi-character IPA patterns mapped into the 25-phoneme space (longest first)
DIGRAPH_TO_25: list[tuple[str, list[str]]] = [
    ("tʃh", ["ʧ"]), ("tɕh", ["ʧ"]), ("tʂh", ["ʧ"]), ("ts.h", ["ʧ"]),
    ("tʃ", ["ʧ"]), ("tɕ", ["ʧ"]), ("tʂ", ["ʧ"]), ("ts.", ["ʧ"]), ("tS", ["ʧ"]),
    ("dʒ", ["ʧ"]), ("dʑ", ["ʧ"]), ("dʐ", ["ʧ"]), ("dZ", ["ʧ"]),
    ("tsh", ["t", "s"]), ("ts", ["t", "s"]), ("dz", ["d", "z"]),
    ("ph", ["p"]), ("th", ["t"]), ("kh", ["k"]),
    ("eɪ", ["e", "i"]), ("aɪ", ["a", "i"]), ("oʊ", ["o", "u"]), ("əʊ", ["o", "u"]),
    ("aʊ", ["a", "u"]), ("ɑʊ", ["a", "u"]), ("ɔɪ", ["o", "i"]),
    ("ɑːɹ", ["a", "r"]), ("ɔːɹ", ["o", "r"]), ("oːɹ", ["o", "r"]),
    ("ɛɹ", ["e", "r"]), ("ɪɹ", ["i", "r"]), ("ʊɹ", ["u", "r"]),
    ("ɚ", ["e", "r"]), ("ɝ", ["e", "r"]),
    ("əl", ["e", "l"]), ("ən", ["e", "n"]),
]

# Single-character IPA / espeak symbols mapped into the 25-phoneme space
CHAR_TO_25: dict[str, list[str]] = {
    # Exact 25-phoneme inventory
    "p": ["p"], "b": ["b"], "t": ["t"], "d": ["d"], "k": ["k"], "ɡ": ["ɡ"], "g": ["ɡ"],
    "ʧ": ["ʧ"], "m": ["m"], "n": ["n"], "ŋ": ["ŋ"],
    "f": ["f"], "v": ["v"], "s": ["s"], "z": ["z"], "ʃ": ["ʃ"], "h": ["h"],
    "l": ["l"], "r": ["r"], "j": ["j"], "w": ["w"],
    "a": ["a"], "e": ["e"], "i": ["i"], "o": ["o"], "u": ["u"],
    # Consonant allophones & near neighbors
    "ʈ": ["t"], "ɖ": ["d"], "c": ["k"], "ɟ": ["ɡ"], "q": ["k"], "ʔ": [],
    "ɳ": ["n"], "ɲ": ["n", "j"], "ɴ": ["ŋ"], "N": ["ŋ"],
    "ɾ": ["r"], "ɹ": ["r"], "ɻ": ["r"], "ɽ": ["r"], "ʁ": ["r"], "ʀ": ["r"],
    "ɸ": ["f"], "β": ["v"], "ʋ": ["v"], "θ": ["s"], "ð": ["d"],
    "ʒ": ["ʃ"], "ʂ": ["ʃ"], "ɕ": ["ʃ"], "ʑ": ["ʃ"], "ç": ["ʃ"], "ʝ": ["j"],
    "x": ["h"], "ɣ": ["ɡ"], "χ": ["h"], "ħ": ["h"], "ʕ": ["h"], "ɦ": ["h"],
    "ɫ": ["l"], "ɭ": ["l"], "ʎ": ["l", "j"], "ɬ": ["l"],
    "ɰ": ["w"], "ɥ": ["w"],
    "ʦ": ["t", "s"], "ʣ": ["d", "z"], "ʨ": ["ʧ"], "ʥ": ["ʧ"], "ʤ": ["ʧ"], "ꭧ": ["ʧ"],
    "T": ["t"], "S": ["s"],
    # Vowel allophones & near neighbors
    "ɑ": ["a"], "ɐ": ["a"], "æ": ["a"], "ä": ["a"], "ʌ": ["a"], "ɒ": ["o"],
    "ɛ": ["e"], "ə": ["e"], "ɜ": ["e"], "ø": ["e"], "œ": ["e"], "ɵ": ["o"], "ɤ": ["o"],
    "ɪ": ["i"], "ɨ": ["i"], "y": ["i"], "ᵻ": ["i"], "ᵊ": ["e"],
    "ɔ": ["o"], "ʊ": ["u"], "ɯ": ["u"], "ʉ": ["u"],
    # Misaki diphthongs if ever passed through
    "A": ["e", "i"], "I": ["a", "i"], "O": ["o", "u"], "Q": ["o", "u"], "W": ["a", "u"], "Y": ["o", "i"],
}


def save_mapping_table(out_path: Path) -> None:
    out_path.write_text(
        json.dumps(
            {
                "inventory_25": PHONEMES_25,
                "espeak_lang_map": ESPEAK_LANG_MAP,
                "digraph_to_25": DIGRAPH_TO_25,
                "char_to_25": CHAR_TO_25,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def ipa_to_25(ipa_str: str) -> list[str]:
    """Deterministically project an IPA / espeak string into the 25-phoneme space."""
    # Remove espeak language-switch tags like "(en)" or "(ja)"
    s = re.sub(r"\([a-z\-]+\)", " ", ipa_str)
    # Strip tone digits, stress, length, diacritics, punctuation
    s = re.sub(r"[ˈˌː:ʲʰᵝ̃12345\u0300-\u036f\u02d0\u02b0-\u02ff]", "", s)
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        matched = False
        for pat, repl in DIGRAPH_TO_25:
            if s.startswith(pat, i):
                out.extend(repl)
                i += len(pat)
                matched = True
                break
        if matched:
            continue
        ch = s[i]
        if ch in CHAR_TO_25:
            out.extend(CHAR_TO_25[ch])
        i += 1
    return out


def _ja_to_kana(text: str) -> str:
    """Convert any Japanese kanji to hiragana so espeak-ng reads them instead of saying 'chinese letter'."""
    parts = _KAKASI.convert(text)
    return " ".join(p["hira"] for p in parts if p["hira"].strip())


@lru_cache(maxsize=65536)
def transcript_to_ipa(text: str, lang: str) -> str:
    """Run receiver-language G2P on a Whisper transcript."""
    text = text.strip()
    if not text:
        return ""
    if lang == "ja":
        text = _ja_to_kana(text)
    espeak_lang = ESPEAK_LANG_MAP[lang]
    try:
        ipa = phonemize(
            text,
            language=espeak_lang,
            backend="espeak",
            strip=True,
            preserve_punctuation=False,
            with_stress=False,
        )
        return ipa if isinstance(ipa, str) else " ".join(ipa)
    except Exception:
        return ""


def transcript_to_25(text: str, lang: str) -> list[str]:
    return ipa_to_25(transcript_to_ipa(text, lang))


def self_test() -> None:
    samples = {
        "en": "pata mana sila",
        "es": "pata mana sila",
        "fr": "pata mana sila",
        "it": "pata mana sila",
        "ja": "パタ マナ シラ 日本",
        "zh": "帕塔 玛纳 希拉",
    }
    for lang, txt in samples.items():
        ipa = transcript_to_ipa(txt, lang)
        p25 = ipa_to_25(ipa)
        print(f"[{lang}] {txt:18s} -> ipa={ipa:25s} -> 25={''.join(p25)}")


if __name__ == "__main__":
    self_test()
