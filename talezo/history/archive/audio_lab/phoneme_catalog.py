"""Verified Kokoro-82M phoneme catalog with IPA metadata and safe file IDs."""
from dataclasses import dataclass, asdict
from typing import List


@dataclass(frozen=True)
class PhonemeSpec:
    symbol: str
    codepoint: str
    slug: str
    kind: str          # "vowel" | "consonant"
    subgroup: str      # e.g., "monophthong", "plosive", "fricative", ...
    ipa_desc: str      # plain IPA articulatory description
    example: str       # familiar anchor word (if any)


VOWELS: List[PhonemeSpec] = [
    # Standard IPA monophthongs (23)
    PhonemeSpec("i", "U+0069", "v_i", "vowel", "monophthong", "close front unrounded", "fleece / si"),
    PhonemeSpec("y", "U+0079", "v_y", "vowel", "monophthong", "close front rounded", "French tu"),
    PhonemeSpec("ɨ", "U+0268", "v_i_bar", "vowel", "monophthong", "close central unrounded", "Russian ы"),
    PhonemeSpec("ɯ", "U+026F", "v_u_unrnd", "vowel", "monophthong", "close back unrounded", "Japanese u"),
    PhonemeSpec("u", "U+0075", "v_u", "vowel", "monophthong", "close back rounded", "goose / tu"),
    PhonemeSpec("ɪ", "U+026A", "v_ih", "vowel", "monophthong", "near-close front unrounded", "kit"),
    PhonemeSpec("ʊ", "U+028A", "v_uh", "vowel", "monophthong", "near-close back rounded", "foot"),
    PhonemeSpec("e", "U+0065", "v_e", "vowel", "monophthong", "close-mid front unrounded", "Spanish se"),
    PhonemeSpec("ø", "U+00F8", "v_oe_close", "vowel", "monophthong", "close-mid front rounded", "French peu"),
    PhonemeSpec("ɤ", "U+0264", "v_o_unrnd", "vowel", "monophthong", "close-mid back unrounded", "Mandarin e"),
    PhonemeSpec("o", "U+006F", "v_o", "vowel", "monophthong", "close-mid back rounded", "Spanish so"),
    PhonemeSpec("ə", "U+0259", "v_schwa", "vowel", "monophthong", "mid central (schwa)", "about"),
    PhonemeSpec("ɚ", "U+025A", "v_er", "vowel", "monophthong", "r-colored mid central", "US letter"),
    PhonemeSpec("ɛ", "U+025B", "v_eh", "vowel", "monophthong", "open-mid front unrounded", "dress"),
    PhonemeSpec("œ", "U+0153", "v_oe_open", "vowel", "monophthong", "open-mid front rounded", "French peur"),
    PhonemeSpec("ɜ", "U+025C", "v_er_open", "vowel", "monophthong", "open-mid central unrounded", "UK nurse"),
    PhonemeSpec("ʌ", "U+028C", "v_ah_strut", "vowel", "monophthong", "open-mid back unrounded", "strut"),
    PhonemeSpec("ɔ", "U+0254", "v_aw", "vowel", "monophthong", "open-mid back rounded", "thought"),
    PhonemeSpec("æ", "U+00E6", "v_ae", "vowel", "monophthong", "near-open front unrounded", "trap"),
    PhonemeSpec("ɐ", "U+0250", "v_a_near", "vowel", "monophthong", "near-open central", "Portuguese a / German er"),
    PhonemeSpec("a", "U+0061", "v_a", "vowel", "monophthong", "open front unrounded", "Spanish pa"),
    PhonemeSpec("ɑ", "U+0251", "v_aa", "vowel", "monophthong", "open back unrounded", "palm"),
    PhonemeSpec("ɒ", "U+0252", "v_aa_rnd", "vowel", "monophthong", "open back rounded", "UK lot"),
    # Misaki reduced vowels (2)
    PhonemeSpec("ᵊ", "U+1D4A", "v_schwa_mod", "vowel", "reduced", "Misaki muted schwa", "pixel"),
    PhonemeSpec("ᵻ", "U+1D7B", "v_ih_bar", "vowel", "reduced", "Misaki reduced centralized i/schwa", "boxes"),
    # Misaki diphthongs (6)
    PhonemeSpec("A", "U+0041", "v_dip_A", "vowel", "diphthong", "Misaki diphthong /eɪ/", "hey"),
    PhonemeSpec("I", "U+0049", "v_dip_I", "vowel", "diphthong", "Misaki diphthong /aɪ/", "high"),
    PhonemeSpec("O", "U+004F", "v_dip_O", "vowel", "diphthong", "Misaki US diphthong /oʊ/", "US go"),
    PhonemeSpec("Q", "U+0051", "v_dip_Q", "vowel", "diphthong", "Misaki UK diphthong /əʊ/", "UK go"),
    PhonemeSpec("W", "U+0057", "v_dip_W", "vowel", "diphthong", "Misaki diphthong /aʊ/", "how"),
    PhonemeSpec("Y", "U+0059", "v_dip_Y", "vowel", "diphthong", "Misaki diphthong /ɔɪ/", "soy"),
]

CONSONANTS: List[PhonemeSpec] = [
    # Plosives (12)
    PhonemeSpec("p", "U+0070", "c_p", "consonant", "plosive", "voiceless bilabial plosive", "pat"),
    PhonemeSpec("b", "U+0062", "c_b", "consonant", "plosive", "voiced bilabial plosive", "bat"),
    PhonemeSpec("t", "U+0074", "c_t", "consonant", "plosive", "voiceless alveolar plosive", "tap"),
    PhonemeSpec("d", "U+0064", "c_d", "consonant", "plosive", "voiced alveolar plosive", "day"),
    PhonemeSpec("ʈ", "U+0288", "c_t_retro", "consonant", "plosive", "voiceless retroflex plosive", "Hindi ट"),
    PhonemeSpec("ɖ", "U+0256", "c_d_retro", "consonant", "plosive", "voiced retroflex plosive", "Hindi ड"),
    PhonemeSpec("c", "U+0063", "c_c_pal", "consonant", "plosive", "voiceless palatal plosive", "Hungarian ty"),
    PhonemeSpec("ɟ", "U+025F", "c_j_pal", "consonant", "plosive", "voiced palatal plosive", "Hungarian gy"),
    PhonemeSpec("k", "U+006B", "c_k", "consonant", "plosive", "voiceless velar plosive", "cat"),
    PhonemeSpec("ɡ", "U+0261", "c_g", "consonant", "plosive", "voiced velar plosive", "go"),
    PhonemeSpec("q", "U+0071", "c_q", "consonant", "plosive", "voiceless uvular plosive", "Arabic qaf"),
    PhonemeSpec("ʔ", "U+0294", "c_glottal", "consonant", "plosive", "glottal stop", "uh-oh"),
    # Nasals (6)
    PhonemeSpec("m", "U+006D", "c_m", "consonant", "nasal", "voiced bilabial nasal", "map"),
    PhonemeSpec("n", "U+006E", "c_n", "consonant", "nasal", "voiced alveolar nasal", "nap"),
    PhonemeSpec("ɳ", "U+0273", "c_n_retro", "consonant", "nasal", "voiced retroflex nasal", "Hindi ण"),
    PhonemeSpec("ɲ", "U+0272", "c_n_pal", "consonant", "nasal", "voiced palatal nasal", "Spanish ñ"),
    PhonemeSpec("ŋ", "U+014B", "c_ng", "consonant", "nasal", "voiced velar nasal", "sing"),
    PhonemeSpec("ɴ", "U+0274", "c_n_uvul", "consonant", "nasal", "voiced uvular nasal", "Japanese final N"),
    # Trills, taps, flaps (4)
    PhonemeSpec("r", "U+0072", "c_r_trill", "consonant", "trill_tap", "voiced alveolar trill", "Spanish perro"),
    PhonemeSpec("ɾ", "U+027E", "c_r_tap", "consonant", "trill_tap", "voiced alveolar tap", "Spanish pero"),
    PhonemeSpec("ɽ", "U+027D", "c_r_retro", "consonant", "trill_tap", "voiced retroflex flap", "Hindi ड़"),
    PhonemeSpec("T", "U+0054", "c_T_flap", "consonant", "trill_tap", "Misaki US alveolar flap", "US butter"),
    # Fricatives (19)
    PhonemeSpec("ɸ", "U+0278", "c_phi", "consonant", "fricative", "voiceless bilabial fricative", "Japanese fu"),
    PhonemeSpec("β", "U+03B2", "c_beta", "consonant", "fricative", "voiced bilabial fricative", "Spanish haba"),
    PhonemeSpec("f", "U+0066", "c_f", "consonant", "fricative", "voiceless labiodental fricative", "fan"),
    PhonemeSpec("v", "U+0076", "c_v", "consonant", "fricative", "voiced labiodental fricative", "van"),
    PhonemeSpec("θ", "U+03B8", "c_theta", "consonant", "fricative", "voiceless dental fricative", "thin"),
    PhonemeSpec("ð", "U+00F0", "c_eth", "consonant", "fricative", "voiced dental fricative", "this"),
    PhonemeSpec("s", "U+0073", "c_s", "consonant", "fricative", "voiceless alveolar fricative", "sip"),
    PhonemeSpec("z", "U+007A", "c_z", "consonant", "fricative", "voiced alveolar fricative", "zip"),
    PhonemeSpec("ʃ", "U+0283", "c_sh", "consonant", "fricative", "voiceless postalveolar fricative", "ship"),
    PhonemeSpec("ʒ", "U+0292", "c_zh", "consonant", "fricative", "voiced postalveolar fricative", "measure"),
    PhonemeSpec("ʂ", "U+0282", "c_s_retro", "consonant", "fricative", "voiceless retroflex fricative", "Mandarin sh"),
    PhonemeSpec("ɕ", "U+0255", "c_sh_pal", "consonant", "fricative", "voiceless alveolo-palatal fricative", "Mandarin x / Japanese sh"),
    PhonemeSpec("ç", "U+00E7", "c_c_ced", "consonant", "fricative", "voiceless palatal fricative", "German ich"),
    PhonemeSpec("ʝ", "U+029D", "c_j_fric", "consonant", "fricative", "voiced palatal fricative", "Spanish yo"),
    PhonemeSpec("x", "U+0078", "c_x", "consonant", "fricative", "voiceless velar fricative", "Spanish j / German Bach"),
    PhonemeSpec("ɣ", "U+0263", "c_gamma", "consonant", "fricative", "voiced velar fricative", "Spanish lago"),
    PhonemeSpec("χ", "U+03C7", "c_chi", "consonant", "fricative", "voiceless uvular fricative", "Dutch g"),
    PhonemeSpec("ʁ", "U+0281", "c_r_uvul", "consonant", "fricative", "voiced uvular fricative", "French r"),
    PhonemeSpec("h", "U+0068", "c_h", "consonant", "fricative", "voiceless glottal fricative", "hat"),
    # Approximants & laterals (9)
    PhonemeSpec("ʋ", "U+028B", "c_v_approx", "consonant", "approximant", "voiced labiodental approximant", "Hindi v"),
    PhonemeSpec("ɹ", "U+0279", "c_r_eng", "consonant", "approximant", "voiced alveolar approximant", "English red"),
    PhonemeSpec("ɻ", "U+027B", "c_r_retro_app", "consonant", "approximant", "voiced retroflex approximant", "Mandarin r"),
    PhonemeSpec("j", "U+006A", "c_j", "consonant", "approximant", "voiced palatal approximant", "yes"),
    PhonemeSpec("ɰ", "U+0270", "c_vel_app", "consonant", "approximant", "voiced velar approximant", "Japanese w"),
    PhonemeSpec("w", "U+0077", "c_w", "consonant", "approximant", "voiced labial-velar approximant", "wet"),
    PhonemeSpec("ɥ", "U+0265", "c_lab_pal", "consonant", "approximant", "voiced labial-palatal approximant", "French huit"),
    PhonemeSpec("l", "U+006C", "c_l", "consonant", "lateral", "voiced alveolar lateral approximant", "let"),
    PhonemeSpec("ʎ", "U+028E", "c_l_pal", "consonant", "lateral", "voiced palatal lateral approximant", "Italian gli"),
    # Affricates (7)
    PhonemeSpec("ʦ", "U+02A6", "c_ts", "consonant", "affricate", "voiceless alveolar affricate", "cats / Japanese tsu"),
    PhonemeSpec("ʣ", "U+02A3", "c_dz", "consonant", "affricate", "voiced alveolar affricate", "Italian zero"),
    PhonemeSpec("ʧ", "U+02A7", "c_ch", "consonant", "affricate", "voiceless postalveolar affricate", "church"),
    PhonemeSpec("ʤ", "U+02A4", "c_dj", "consonant", "affricate", "voiced postalveolar affricate", "judge"),
    PhonemeSpec("ʨ", "U+02A8", "c_tc_pal", "consonant", "affricate", "voiceless alveolo-palatal affricate", "Mandarin j / Japanese ch"),
    PhonemeSpec("ʥ", "U+02A5", "c_dz_pal", "consonant", "affricate", "voiced alveolo-palatal affricate", "Japanese j"),
    PhonemeSpec("ꭧ", "U+AB67", "c_ts_retro", "consonant", "affricate", "voiceless retroflex affricate /ʈʂ/", "Mandarin zh/ch"),
    # Special Kokoro/Misaki token (1)
    PhonemeSpec("S", "U+0053", "c_S_special", "consonant", "special", "Kokoro/Misaki capital S token", "empirical check"),
]

ALL_PHONEMES: List[PhonemeSpec] = VOWELS + CONSONANTS

PROSODY_PROBES = [
    # Stress placement contrast (Kokoro requires ˈ / ˌ immediately before the vowel)
    {"id": "stress_initial", "group": "stress", "desc": "Initial stress: pˈɑtɑkɑ", "phonemes": "pˈɑtɑkɑ, pˈɑtɑkɑ."},
    {"id": "stress_medial", "group": "stress", "desc": "Medial stress: pɑtˈɑkɑ", "phonemes": "pɑtˈɑkɑ, pɑtˈɑkɑ."},
    {"id": "stress_final", "group": "stress", "desc": "Final stress: pɑtɑkˈɑ", "phonemes": "pɑtɑkˈɑ, pɑtɑkˈɑ."},
    {"id": "stress_secondary", "group": "stress", "desc": "Secondary + primary: pˌɑtɑkˈɑmɑ", "phonemes": "pˌɑtɑkˈɑmɑ, pˌɑtɑkˈɑmɑ."},
    # Vowel length contrast
    {"id": "length_short_a", "group": "length", "desc": "Short vowel: pˈɑtɑ", "phonemes": "pˈɑtɑ, mˈɑnɑ, sˈɑlɑ."},
    {"id": "length_long_a", "group": "length", "desc": "Long vowel: pˈɑːtɑ", "phonemes": "pˈɑːtɑ, mˈɑːnɑ, sˈɑːlɑ."},
    {"id": "length_short_i", "group": "length", "desc": "Short vowel: pˈiti", "phonemes": "pˈiti, mˈini, sˈili."},
    {"id": "length_long_i", "group": "length", "desc": "Long vowel: pˈiːti", "phonemes": "pˈiːti, mˈiːni, sˈiːli."},
    # Modifiers / diacritics
    {"id": "mod_nasal_a", "group": "modifier", "desc": "Nasalized vowel: ɑ̃", "phonemes": "pˈɑ̃tɑ, mˈɑ̃nɑ, sˈɑ̃lɑ."},
    {"id": "mod_aspirated_p", "group": "modifier", "desc": "Aspirated stop: pʰ vs p", "phonemes": "pʰˈɑtɑ, pˈɑtɑ, tʰˈɑkɑ, tˈɑkɑ."},
    {"id": "mod_palatal_n", "group": "modifier", "desc": "Palatalized: nʲ / tʲ", "phonemes": "nʲˈɑmɑ, tʲˈɑkɑ, lʲˈɑsɑ."},
    {"id": "mod_labial_u", "group": "modifier", "desc": "Compressed/labialized: ɯᵝ", "phonemes": "pˈɯᵝtɑ, mˈɯᵝnɑ, sˈɯᵝlɑ."},
    # Pitch / tone arrows
    {"id": "pitch_level", "group": "pitch", "desc": "Level arrow →", "phonemes": "pɑ→ tɑ→ kɑ→ mɑ→."},
    {"id": "pitch_rising", "group": "pitch", "desc": "Rising arrow ↗", "phonemes": "pɑ↗ tɑ↗ kɑ↗ mɑ↗."},
    {"id": "pitch_falling", "group": "pitch", "desc": "Falling arrow ↘", "phonemes": "pɑ↘ tɑ↘ kɑ↘ mɑ↘."},
    {"id": "pitch_downstep", "group": "pitch", "desc": "Downstep arrow ↓", "phonemes": "pɑ↓ tɑ↓ kɑ↓ mɑ↓."},
    {"id": "pitch_mixed", "group": "pitch", "desc": "Alternating pitch ↗ ↘ → ↓", "phonemes": "pɑ↗ tɑ↘ kɑ→ mɑ↓, pɑ↗ tɑ↘ kɑ→ mɑ↓."},
    # Punctuation pacing
    {"id": "punct_space", "group": "punctuation", "desc": "Space only", "phonemes": "pˈɑtɑ mˈɑnɑ sˈɑlɑ kˈɑlɑ"},
    {"id": "punct_comma", "group": "punctuation", "desc": "Comma pauses", "phonemes": "pˈɑtɑ, mˈɑnɑ, sˈɑlɑ, kˈɑlɑ."},
    {"id": "punct_semicolon", "group": "punctuation", "desc": "Semicolon pauses", "phonemes": "pˈɑtɑ; mˈɑnɑ; sˈɑlɑ; kˈɑlɑ."},
    {"id": "punct_emdash", "group": "punctuation", "desc": "Em-dash pauses", "phonemes": "pˈɑtɑ — mˈɑnɑ — sˈɑlɑ — kˈɑlɑ."},
    {"id": "punct_ellipsis", "group": "punctuation", "desc": "Ellipsis pauses", "phonemes": "pˈɑtɑ… mˈɑnɑ… sˈɑlɑ… kˈɑlɑ."},
    {"id": "punct_question", "group": "punctuation", "desc": "Question intonation ?", "phonemes": "pˈɑtɑ mˈɑnɑ? sˈɑlɑ kˈɑlɑ?"},
    {"id": "punct_exclaim", "group": "punctuation", "desc": "Exclamation intonation !", "phonemes": "pˈɑtɑ mˈɑnɑ! sˈɑlɑ kˈɑlɑ!"},
]


def to_dict_list() -> list[dict]:
    return [asdict(p) for p in ALL_PHONEMES]
