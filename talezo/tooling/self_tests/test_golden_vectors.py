#!/usr/bin/env python3
"""Golden positive and negative test vectors for evaluation/validator.py.

Tests core specification compliance across:
  - Locked public API of evaluation/validator.py
  - >= 12 positive and >= 12 negative golden vectors for each of the 12 core
    construction families (>= 288 vectors total)
  - All core Spec inline examples (Sections 4-10) + Appendix A
  - All 497/497 example sentences in language/talezo_dictionary_v1_0_en.csv
  - Q&A pair validation (D45), 2-syllable name validation (D46), veiled speech
    cipher round-trips (D60), and lossless compact expansion/compression (D66)

The retired root shachoshu stands in for a reserved root in the coinage (D48)
vectors, because every other reserved root now has a meaning.

Supports --report <json_path>. Exits 0 iff 100% of checks pass.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CODE_DIR = ROOT_DIR / "evaluation"
DEFAULT_DICT_CSV = ROOT_DIR / "language" / "talezo_dictionary_v1_0_en.csv"

if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

IMPORT_ERROR: Exception | None = None
try:
    import validator as validator_v1  # type: ignore[import-not-found]
except Exception as exc:  # pragma: no cover - red baseline before the validator exists
    validator_v1 = None  # type: ignore[assignment]
    IMPORT_ERROR = exc


# Independent Spec 9.7 syllable table (0..92; excludes yi, wu)
EXPECTED_SYLLABLES_93: list[str] = (
    "pa pe pi po pu ba be bi bo bu ta te ti to tu da de di do du "
    "ka ke ki ko ku ga ge gi go gu cha che chi cho chu ma me mi mo mu "
    "na ne ni no nu fa fe fi fo fu va ve vi vo vu sa se si so su "
    "za ze zi zo zu sha she shi sho shu ha he hi ho hu la le li lo lu "
    "ra re ri ro ru ya ye yo yu wa we wi wo"
).split()

EXPECTED_UTTERANCE_KEYS = {
    "ok",
    "reason",
    "constructions",
    "clauses",
    "evidentials",
    "final_particle",
    "is_compact",
    "is_veiled",
}

EXPECTED_QA_KEYS = {"ok", "reason", "qa_type"}

_REF_SYL_INDEX = {s: i for i, s in enumerate(EXPECTED_SYLLABLES_93)}
_REF_SYL_RE = re.compile(r"(?:ch|sh|[pbtdkgmnfvszhlryw])[aeiou]")


def _independent_veiled_encrypt(clause: str, key: list[int], addressee_name: str) -> str:
    """Independent reference Spec 9.7 veiled-speech encoder for non-circular tests."""
    words = clause[:-1].split()
    k = 0
    out: list[str] = []
    for word in words:
        syls = _REF_SYL_RE.findall(word)
        assert "".join(syls) == word, f"Non-CV word in test setup: {word}"
        shifted: list[str] = []
        for syl in syls:
            idx = (_REF_SYL_INDEX[syl] + key[k % len(key)]) % 93
            shifted.append(EXPECTED_SYLLABLES_93[idx])
            k += 1
        out.append("".join(shifted))
    return f"{addressee_name}ni redale; {' '.join(out)}."


# Each golden vector is (utterance, extra_meta_dict)
# extra_meta_dict supports:
#   allow_reserved: set[str] | None
#   particle: str (expected final_particle for positives)
#   evidentials: list[str] (expected exact evidentials list for positives)
#   evidential_set: set[str] (when verb pair could emit 1 or 2 entries)
#   is_compact: bool
#   is_veiled: bool
GOLDEN_VECTORS: dict[str, dict[str, list[tuple[str, dict[str, Any]]]]] = {
    "1_core": {
        "positive": [
            ("biletiga lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga lufopini vazishupa romihano da.", {"particle": "da", "evidentials": ["no"]}),
            ("winiwoga fashokiga fashokide bofeshapa bekoruki wa.", {"particle": "wa", "evidentials": ["ki"]}),
            ("vozufi biletiga winiwopa huchelipa fashokipa howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("fomushiga shoheme lohoshako shoheme ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("wahoso chobalaga chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga fenumopa bipameko kuvela; lufopiga vazishupa hachaheko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("dazuvoga fenumopa nidazaro hotobo; zohogiga remanoro ka.", {"particle": "ka", "evidentials": ["ro", "ro"]}),
            ("biletiga bugaduko rishunu; luraluga misowari ka.", {"particle": "ka", "evidentials": ["ko", "ri"]}),
            ("biletiga zohogipa nidazako fevese; shireyopa shoheme rehemoko shoheme ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("lufopiga vazishupa bipameko dohoze; lufopiga fenumopa lohoshako ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("biletiga bugaduko bozugo; hoyokuga chasudeko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("chobalaga chegepoko shobusha; biletiga lufopipa podezako ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("biletiga hogawapa hachaheko shabuvu; biletiga nachiwapa bipameko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("biletiga hoyokupa vafopoko gomesho; chobalaga chegepoko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("weshikuga zesuyako zawaka; dazuvoga lohoshako ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("biletiga hoyokupa vafopoko fagofa; chobalaga chegepoko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
            ("biletiga nachiwapa lufopini tafachako ya.", {"particle": "ya", "evidentials": ["ko"]}),
            ("seshogoga zusonopa hugufako shi.", {"particle": "shi", "evidentials": ["ko"]}),
            ("dariko, dariko.", {"particle": "", "evidentials": []}),
            ("nomaki.", {"particle": "", "evidentials": []}),
            ("pakino.", {"particle": "", "evidentials": []}),
            ("shinopa.", {"particle": "", "evidentials": []}),
        ],
        "negative": [
            ("biletiko lufopipa shotumuko ka.", {}),
            ("biletiga lufopipa bekoruga ka.", {}),
            ("winiwoga fashokipa bekoruko ka.", {}),
            ("biletiga lufopipa shoheme shotumuko ka.", {}),
            ("shoheme biletiga lufopipa shotumuko shoheme ka.", {}),
            ("biletiga lufopipa shotumuko.", {}),
            ("biletiga lufopipa shotumuko ze.", {}),
            ("biletiga lufopipa shotumuko, ka.", {}),
            ("lufopiga buzefepa bekoruko ma?", {}),
            ("biletiga lufopipa shotumuko ka!", {}),
            ("Biletiga lufopipa shotumuko ka.", {}),
            ("biletiga lufopipa ka.", {}),
            ("biletiga lufopipa shotumuko bekoruko ka.", {}),
            ("biletiga misowako kuvela lufopiga vigewako ka.", {}),
            ("vozufiko biletiga misowako ka.", {}),
            ("biletiga winiwopa bekoruko ka.", {}),
        ],
    },
    "2_be_predicate": {
        "positive": [
            ("fashokiga winiwoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("bofeshaga mashadono ka.", {"particle": "ka", "evidentials": ["no"]}),
            ("hoyokuga chasudeki da.", {"particle": "da", "evidentials": ["ki"]}),
            ("zohogiga remanoro ka.", {"particle": "ka", "evidentials": ["ro"]}),
            ("bunawiga gepenari wa.", {"particle": "wa", "evidentials": ["ri"]}),
            ("vozufi chobalaga sochibuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("fashokiga shoheme winiwoko shoheme da.", {"particle": "da", "evidentials": ["ko"]}),
            ("wahoso chobalaga sochibuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("lebehega hoyokuni gepenako da.", {"particle": "da", "evidentials": ["ko"]}),
            ("gimiviga nusabade hucheliko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("sikuzega gulayaga winiwoko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("fashokiga winiwoko bozugo; bofeshaga zigobiko ka.", {"particle": "ka", "evidentials": ["ko", "ko"]}),
        ],
        "negative": [
            ("fashokiga winiwo ka.", {}),
            ("fashokiga winiwoga ka.", {}),
            ("biletiga fashokiko ka.", {}),
            ("chiviboga makeweko ka.", {}),
            ("fashokiga vozufiko ka.", {}),
            ("biletiga shohemeko ka.", {}),
            ("fashokiga winiwoko bekoruko ka.", {}),
            ("fashokiga shoheme winiwoko ka.", {}),
            ("fashokiga winiwoko.", {}),
            ("fashokiga winiwoko hucheliko ka.", {}),
            ("fashokiga winiwoga hucheliga ka.", {}),
            ("fashokiga bozugoko ka.", {}),
        ],
    },
    "3_possession": {
        "positive": [
            ("lufopiga biletipa gowibapa shemibako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("biletiga dazuvopa shoyubipa yeleviko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("zarifega hoyokuga gepenako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga zarifeni fashokini vazishupa romihako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga rofakode gimivide kerehopa lukuyuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("hucheliga zarifega hoyokuga gepenako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga dazuvopa winiwopa shoyubipa yeleviko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("hucheliga dazuvoga winiwoga fenumoga remanoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga minopa fashokipa howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga nachiwapa shireyopa rehemoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga shifechide hogawade loshadiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga hogawapa viwibepa hachaheko ka.", {"particle": "ka", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("lufopiga bileti gowibapa shemibako ma.", {}),
            ("lufopiga biletipa gowiba shemibako ma.", {}),
            ("biletiga dazuvoko shoyubipa yeleviko ka.", {}),
            ("biletiga winiwopa, fashokipa howeneko ka.", {}),
            ("biletiga dazuvoga, shoyubipa yeleviko ka.", {}),
            ("biletiga winiwoga dazuvopa shoyubipa yeleviko ka.", {}),
            ("biletiga dazuvopa winiwoga shoyubipa yeleviko ka.", {}),
            ("biletiga dazuvopa shoyubini, gowibapa yeleviko ka.", {}),
            ("biletiga dazuvopa, fashokipa, shoyubipa yeleviko ka.", {}),
            ("biletiga dazuvopa shoyubiko ka.", {}),
            ("biletiga mino fashokipa howeneko ka.", {}),
            ("biletiga fashokipa winiwopa howeneko ka.", {}),
        ],
    },
    "4_quote": {
        "positive": [
            ("chiviboga lohoshaki duhisha; seshogoga zusonopa hugufako shi.", {"particle": "shi", "evidentials": ["ki", "ko"]}),
            ("minoga lohoshaki duhisha; biletiga gimivipa bekoruko ka.", {"particle": "ka", "evidentials": ["ki", "ko"]}),
            ("zarifega zabahuki duhisha; lufopiga hoyokupa vafopoko da.", {"particle": "da", "evidentials": ["ki", "ko"]}),
            ("luraluga gufoloki duhisha; lufopiga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ki", "ko"]}),
            ("dazuvoga yeleviki duhisha; fashokiga winiwoko ka.", {"particle": "ka", "evidentials": ["ki", "ko"]}),
            ("chiviboga podezaki duhisha; bofeshaga rozashiko ka.", {"particle": "ka", "evidentials": ["ki", "ko"]}),
            ("lufopiga danemeki duhisha; biletiga shoheme rilumako shoheme ka.", {"particle": "ka", "evidentials": ["ki", "ko"]}),
            ("minoga fadoshoki duhisha; hoyokuga gepenako da.", {"particle": "da", "evidentials": ["ki", "ko"]}),
            ("chiviboga lohoshaki duhisha; lufopiga fenumopa shemibako ya.", {"particle": "ya", "evidentials": ["ki", "ko"]}),
            ("zarifega lohoshaki duhisha; chogoyaga hoburode chegeporo wa.", {"particle": "wa", "evidentials": ["ki", "ro"]}),
            ("weshikuga gufoloki duhisha; ziruloga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ki", "ko"]}),
            ("dazuvoga lohoshaki duhisha; biletipa chiviboga shotumuno ka.", {"particle": "ka", "evidentials": ["ki", "no"]}),
        ],
        "negative": [
            ("chiviboga lohoshaki duhisha seshogoga zusonopa hugufako shi.", {}),
            ("chiviboga lohoshako duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshano duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohosharo duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshari duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshaki duhisha; fashokiga winiwoko.", {}),
            ("chiviboga lohoshaki ka duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshaki duhisha ka; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshaki duhisha.", {}),
            ("chiviboga lohoshaki duhishako; fashokiga winiwoko ka.", {}),
            ("chiviboga duhisha; fashokiga winiwoko ka.", {}),
            ("chiviboga lohoshaki duhisha; fashokiga winiwoga ka.", {}),
        ],
    },
    "5_comparison": {
        "positive": [
            ("fashokiga gimivide gichuboko zigobiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("bofeshaga gonirude gichuboko gohuwoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("chuzunoga hogawade sozehako lezukako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("sikuzega bunawiga hupifode wiguvuko zigobiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("sikuzega chobalaga hupifode shewahuko sochibuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("gimiviga fashokide gichubono huchelino da.", {"particle": "da", "evidentials": ["no"]}),
            ("bofeshaga gonirude sozehaki mashadoki wa.", {"particle": "wa", "evidentials": ["ki"]}),
            ("nusabaga shukazode wiguvuro puwidiro ka.", {"particle": "ka", "evidentials": ["ro"]}),
            ("chobalaga hoyokude shewahuri maluriri ka.", {"particle": "ka", "evidentials": ["ri"]}),
            ("fashokiga gimivide shoheme gichuboko zigobiko shoheme ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga gichubopa huchelipa fashokipa gimivide howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("gichuboga zigobiga fashokiga gimivide chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("fashokiga gimivide gichubo zigobiko ka.", {}),
            ("fashokiga gimivide sozeha lezukako ka.", {}),
            ("fashokiga gimivide gichubono zigobiko ka.", {}),
            ("fashokiga gimivide gichuboga zigobiko ka.", {}),
            ("fashokiga gimivipa gichuboko zigobiko ka.", {}),
            ("fashokiga gimivini gichuboko zigobiko ka.", {}),
            ("fashokiga gimivide zigobiko gichuboko ka.", {}),
            ("biletiga zigobipa gichubopa fashokipa howeneko ka.", {}),
            ("biletiga gichuboga zigobipa fashokipa howeneko ka.", {}),
            ("fashokiga gimivide gichuboko fashokiko ka.", {}),
            ("biletiga gichubopa fashokipa howeneko ka.", {}),
            ("fashokiga gimivide gichuboko bekoruko ka.", {}),
            ("fashokiga gimivide gichuboko wiguvuko zigobiko ka.", {}),
        ],
    },
    "6_topic": {
        "positive": [
            ("hoyokuga gideshi; hoyokuga gepenako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("fashokipa gideshi; biletiga fashokipa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("lufopini gideshi; biletiga vazishupa lufopini romihako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("nusabade gideshi; lebehega nusabade chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("winiwopa fashokipa gideshi; biletiga winiwopa fashokipa howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("minoni gideshi; biletiga vazishupa minoni romihako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga hogawade duchoheko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga mudeyode shoheme duchoheko shoheme da.", {"particle": "da", "evidentials": ["ko"]}),
            ("shachoshuga sochibude chobalade duchoheko da.", {"allow_reserved": {"shachoshu"}, "particle": "da", "evidentials": ["ko"]}),
            ("shachoshuga gideshi; shachoshuga sochibude chobalade duchoheko da.", {"allow_reserved": {"shachoshu"}, "particle": "da", "evidentials": ["ko"]}),
            ("vebedipa, tusiyepa gideshi; lufopiga vebedipa, tusiyepa livuhako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("seshogoga, zusonoga gideshi; seshogoga, zusonoga fochuyuko da.", {"particle": "da", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("hoyokuga; hoyokuga gepenako ka.", {}),
            ("hoyokuga gideshi hoyokuga gepenako ka.", {}),
            ("hoyoku gideshi; hoyokuga gepenako ka.", {}),
            ("biletiga misowako gideshi; hoyokuga gepenako ka.", {}),
            ("biletiga misowako kuvela; hoyokuga gideshi; hoyokuga gepenako ka.", {}),
            ("hoyokuni gideshi; hoyokuga gepenako ka.", {}),
            ("shachoshuga sochibupa chobalapa duchoheko da.", {"allow_reserved": {"shachoshu"}}),
            ("biletiga hogawapa duchoheko ka.", {}),
            ("biletiga hogawa duchoheko ka.", {}),
            ("hoyokuga fashokipa gideshi; hoyokuga gepenako ka.", {}),
            ("gideshi; hoyokuga gepenako ka.", {}),
            ("shachoshuga gideshi; shachoshuga sochibude chobalade duchoheko da.", {}),
            ("hoyokuga gideshiko; hoyokuga gepenako ka.", {}),
        ],
    },
    "7_bare_number": {
        "positive": [
            ("biletiga showinopa hufohapa polipopa badusako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga hufohapa wazusepa rovotepa badusako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga showinopa hufohapa badusako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("zofavega lifikopa gumuzuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("showinoga misowako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("hufohaga moshufoga chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga showinopa guwosipa gimivipa luweboko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga yugushopa lumashepa howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga rovoteni cheshofepa mopafiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("loromiga chobalaga chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("foriwaga zarifega hoyokupa vafopoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga dawechopa wazusepa wopimepa foriwapa badusako ka.", {"particle": "ka", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("biletiga showino badusako ka.", {}),
            ("biletiga hufoha wazuse rovote badusako ka.", {}),
            ("showino hilohoga sahovupa shupegeko ka.", {}),
            ("biletiga 23 badusako ka.", {}),
            ("biletiga 3.5 badusako ka.", {}),
            ("biletiga showinopa hufoha polipopa badusako ka.", {}),
            ("biletiga showinopa hufohapa polipo badusako ka.", {}),
            ("biletiga hufohapa wazuse rovotepa badusako ka.", {}),
            ("biletiga showinopa hufohapa polipoko ka.", {}),
            ("biletiga showinopa hufohapa.", {}),
            ("biletiga showinoko hufohako ka.", {}),
            ("biletiga showinopa hufohapa polipoga ka.", {}),
        ],
    },
    "8_qa": {
        "positive": [
            ("lufopiga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("hoyokuga kicholuko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("lufopiga vebedipa, tusiyepa livuhako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("choshehopa lufopiga bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("biletiga choshehode hogawapa bipameko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("ziruloga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("biletiga ziruloni vazishupa romihako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("weveyode lufopiga hogawapa luweboko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("zokirapa hituchipa lufopiga vusudoko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("shodapupa gimivipa lufopiga yegeyeko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("bulopa lufopiga hoyokupa raguwako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("futuva lufopiga chobalapa lukuyuko ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("movoli luraluga misowako ma.", {"particle": "ma", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("ziruloga buzefepa bekoruko ka.", {}),
            ("choshehopa lufopiga bekoruko da.", {}),
            ("bulopa lufopiga hoyokupa raguwako ka.", {}),
            ("bulopaga lufopiga hoyokupa raguwako ma.", {}),
            ("futuvapa lufopiga chobalapa lukuyuko ma.", {}),
            ("movolide luraluga misowako ma.", {}),
            ("zirulo buzefepa bekoruko ma.", {}),
            ("chosheho lufopiga bekoruko ma.", {}),
            ("weveyo lufopiga hogawapa luweboko ma.", {}),
            ("zokiraga hituchipa lufopiga vusudoko ma.", {}),
            ("shodapuga gimivipa lufopiga yegeyeko ma.", {}),
            ("lufopiga buzefepa bekoruko ma?", {}),
        ],
    },
    "9_name": {
        "positive": [
            ("biletiga minopa zibineko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("minoga lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga takoni vazishupa romihako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("lenaga minopa fashokipa howeneko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("hucheliga zoraga misowako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga minode duchoheko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("zoraga, minoga shupegeko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("minoga luralupa sebisoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga takopa, lenapa zibineko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("sokuga paveni hoyokupa boyochiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("cholega sharipa sebisoki ka.", {"particle": "ka", "evidentials": ["ki"]}),
            ("moraga keloni nachiwapa tafachako da.", {"particle": "da", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("biletiga mipa zibineko ka.", {}),
            ("biletiga mitakapa zibineko ka.", {}),
            ("yinoga lufopipa shotumuko ka.", {}),
            ("wupaga misowako ka.", {}),
            ("mino lufopipa shotumuko ka.", {}),
            ("biletiga mino zibineko ka.", {}),
            ("minoko ka.", {}),
            ("biletiga lufopipa minoko ka.", {}),
            ("huchelipa minoga misowako ka.", {}),
            ("minoga, misowako ka.", {}),
            ("alexga misowako ka.", {}),
            ("payiga misowako ka.", {}),
        ],
    },
    "10_veiled_speech": {
        "positive": [
            ("minoni redale; kupaguni poshadudi yachesena mi.", {"particle": "", "is_veiled": True}),
            ("minoni redale; takokogo gesubana ludiluchu ko.", {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("biletiga lufopipa shotumuko ka.", [0], "tako"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("fashokiga winiwoko ka.", [1], "lena"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("biletiga hogawapa bipameko ka.", [92], "zora"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("lufopiga buzefepa bekoruko ma.", [10, 20, 30], "chole"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("chiviboga shupegeko ya.", [5, 88], "shari"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("seshogoga zusonopa hugufako shi.", [42, 7, 19, 63], "mino"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("fomushiga shoheme lohoshako shoheme ka.", [13, 29], "soku"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("biletiga hufohapa wazusepa rovotepa badusako ka.", [31, 4], "pave"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("minoga lufopipa shotumuko da.", [77, 15], "mora"), {"particle": "", "is_veiled": True}),
            (_independent_veiled_encrypt("biletiga fashokipa shoheme howeneno shoheme wa.", [91, 92, 1], "kelo"), {"particle": "", "is_veiled": True}),
        ],
        "negative": [
            ("minoga redale; kupaguni poshadudi yachesena mi.", {}),
            ("minopa redale; kupaguni poshadudi yachesena mi.", {}),
            ("minode redale; kupaguni poshadudi yachesena mi.", {}),
            ("minoni redale kupaguni poshadudi yachesena mi.", {}),
            ("minoni redale; kupaguni poshadudi yachesena mi", {}),
            ("minoni redale; xqzv abc.", {}),
            ("minoni redale; yipagu wupamu.", {}),
            ("biletini redale; kupaguni poshadudi yachesena mi.", {}),
            ("mini redale; kupaguni poshadudi yachesena mi.", {}),
            ("mitakani redale; kupaguni poshadudi yachesena mi.", {}),
            ("mino redale; kupaguni poshadudi yachesena mi.", {}),
            ("minoni redale; kupaguni; poshadudi.", {}),
            ("redale minoni; kupaguni poshadudi yachesena mi.", {}),
            ("Minoni redale; kupaguni poshadudi yachesena mi.", {}),
        ],
    },
    "11_compact": {
        "positive": [
            ("zuchema winiwo fashokiga bofeshapa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema winiwo hucheli fashokiga bofeshapa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema biletiga fogahepa shoheme zonaduko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema winiwo fashokiga winiwo bofeshapa shoheme bekoruko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema winiwo fashokiga bofeshapa shoheme bekoruko bozugo; hucheli zarifega hoyokupa vafopoko ka.", {"particle": "ka", "evidentials": ["ko", "ko"], "is_compact": True}),
            ("zuchema showino hufoha polipopa biletiga gumuzuko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema biletiga hufoha wazuse rovotepa badusako ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema fashokiga shoheme winiwoko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema winiwo hoyokuga gideshi; winiwo hoyokuga gepenako ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema pugule, sezoche makewega lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema lufopiga hucheli fashokide chobalapa shoheme lukuyuko ma.", {"particle": "ma", "evidentials": ["ko"], "is_compact": True}),
            ("zuchema chiviboga lohoshaki duhisha; winiwo zohogiga remanoko ka.", {"particle": "ka", "evidentials": ["ki", "ko"], "is_compact": True}),
        ],
        "negative": [
            ("winiwo fashokiga bofeshapa bekoruko ka.", {}),
            ("zuchema biletiga fogahepa shoheme zonaduko shoheme ka.", {}),
            ("zuchema winiwo fashoki bofeshapa bekoruko ka.", {}),
            ("biletiga zuchema winiwo fashokipa howeneko ka.", {}),
            ("fashokiga winiwoko bozugo; zuchema bofeshaga zigobiko ka.", {}),
            ("zuchema.", {}),
            ("zuchema biletiga winiwo bekoruko ka.", {}),
            ("zuchema winiwo bekoruko fashokiga ka.", {}),
            ("zuchema shoheme biletiga fogahepa zonaduko ka.", {}),
            ("zuchema fashokiga winiwo ka.", {}),
            ("zuchema winiwo fashokiga bofeshapa bekoruko.", {}),
            ("zuchema hucheli fashokiga winiwo bekoruko ka.", {}),
        ],
    },
    "12_pair": {
        "positive": [
            ("biletiga seshogopa, zusonopa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("lufopiga vebedipa, tusiyepa livuhako ma.", {"particle": "ma", "evidentials": ["ko"]}),
            ("biletiga wofuhupa, nachiwapa chularoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga zashepode, cheyazede hogawapa hachaheko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga muzuvepa, yegolupa nidazako ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("sahovuga, muzuvega nusabade chegepoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("biletiga hoburopa, zusonopa gaviwoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("lebehega zesuyako, lohoshako ka.", {"particle": "ka", "evidential_set": {"ko"}}),
            ("pugulega, sezochega makewega lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
            ("fashokiga hucheliko, vamehiko ka.", {"particle": "ka", "evidential_set": {"ko"}}),
            ("biletiga gimivipa bekoruko, bevukeko ka.", {"particle": "ka", "evidential_set": {"ko"}}),
            ("vebedipa, tusiyepa gideshi; lufopiga vebedipa, tusiyepa livuhako ma.", {"particle": "ma", "evidentials": ["ko"]}),
        ],
        "negative": [
            ("biletiga seshogoga, zusonopa bekoruko ka.", {}),
            ("biletiga seshogopa, zusonopa, hoburopa bekoruko ka.", {}),
            ("biletiga winiwopa, fashokipa howeneko ka.", {}),
            ("biletiga seshogopa, bekoruko ka.", {}),
            ("lebehega zesuyako, lohoshano ka.", {}),
            ("pugulega, sezochepa makewega lufopipa shotumuko ka.", {}),
            ("biletiga lufopipa shotumuko, ka.", {}),
            ("vozufi, biletiga misowako ka.", {}),
            ("lebehega zesuyako lohoshako ka.", {}),
            ("fashokiga hucheliko, vamehino ka.", {}),
            ("fashokiga hucheliko vamehiko ka.", {}),
            ("biletiga seshogopa,, zusonopa bekoruko ka.", {}),
        ],
    },
}


# All complete utterances from Core spec Sections 4-10 and Appendix A
SPEC_EXAMPLES: list[tuple[str, dict[str, Any]]] = [
    # Section 4.6
    ("fashokiga winiwoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 5.2
    ("biletiga minopa zibineko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 5.3
    ("pugulega makewega lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 5.4
    ("biletiga hogawade duchoheko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga mudeyode shoheme duchoheko shoheme da.", {"particle": "da", "evidentials": ["ko"]}),
    ("biletiga winiwode mudeyode chufishuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga chafuchoni hogawapa bipameko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga shifechide hogawade loshadiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 6.3
    ("seshogoga zusonopa hugufako shi.", {"particle": "shi", "evidentials": ["ko"]}),
    # Section 8.1
    ("biletiga lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 8.2
    ("lufopiga biletipa gowibapa shemibako ma.", {"particle": "ma", "evidentials": ["ko"]}),
    # Section 8.3
    ("wimezega fawigupa shoheme bekoruki shoheme wa.", {"particle": "wa", "evidentials": ["ki"]}),
    # Section 8.4
    ("dazuvoga fenumopa nidazaro hotobo; zohogiga remanoro ka.", {"particle": "ka", "evidentials": ["ro", "ro"]}),
    # Section 8.7
    ("fashokiga gimivide gichuboko zigobiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 8.8
    ("shachoshuga sochibude chobalade duchoheko da.", {"allow_reserved": {"shachoshu"}, "particle": "da", "evidentials": ["ko"]}),
    # Section 8.9
    ("lufopiga vebedipa, tusiyepa livuhako ma.", {"particle": "ma", "evidentials": ["ko"]}),
    # Section 8.10
    ("winiwoga fashokiga bofeshapa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": False}),
    ("zuchema winiwo fashokiga bofeshapa bekoruko ka.", {"particle": "ka", "evidentials": ["ko"], "is_compact": True}),
    # Section 9.1
    ("lufopiga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    # Section 9.2
    ("ziruloga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    ("choshehopa lufopiga bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    # Section 9.3
    ("biletiga buzefepa bekoruko da.", {"particle": "da", "evidentials": ["ko"]}),
    ("biletiga buzefepa shoheme bekoruko shoheme da.", {"particle": "da", "evidentials": ["ko"]}),
    # Section 9.4
    ("dariko, dariko.", {"particle": ""}),
    ("nomaki.", {"particle": ""}),
    ("pakino.", {"particle": ""}),
    ("shinopa.", {"particle": ""}),
    # Section 9.5
    ("chiviboga lohoshaki duhisha; seshogoga zusonopa hugufako shi.", {"particle": "shi", "evidentials": ["ki", "ko"]}),
    # Section 9.7
    ("minoni redale; kupaguni poshadudi yachesena mi.", {"particle": "", "is_veiled": True}),
    ("minoni redale; takokogo gesubana ludiluchu ko.", {"particle": "", "is_veiled": True}),
    # Section 9.8
    ("biletiga hoyokupa raguwako ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("hoyokuga kicholuko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    ("biletiga lufopipa shoheme rilumako shoheme ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga sahovuni chashumako ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 9.9
    ("biletiga hoyokupa shazukiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga chafuchoni cheshofepa mopafiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("hoyokuga chasudeko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("lufopiga gimivipa wivogapa pozobeko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    ("lavozaga hoyokupa lufopini boyochiko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("biletiga hogawapa kechekeko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 10.1
    ("biletiga hufohapa wazusepa rovotepa badusako ka.", {"particle": "ka", "evidentials": ["ko"]}),
    # Section 10.2
    ("shachoshuga gideshi; shachoshuga sochibude chobalade duchoheko da.", {"allow_reserved": {"shachoshu"}, "particle": "da", "evidentials": ["ko"]}),
    # Appendix A
    ("biletiga lufopipa shotumuko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("lufopiga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    ("ziruloga buzefepa bekoruko ma.", {"particle": "ma", "evidentials": ["ko"]}),
    ("biletiga buzefepa shoheme bekoruko shoheme da.", {"particle": "da", "evidentials": ["ko"]}),
    ("seshogoga zusonopa hugufako shi.", {"particle": "shi", "evidentials": ["ko"]}),
    ("fashokiga winiwoko ka.", {"particle": "ka", "evidentials": ["ko"]}),
    ("nomaki.", {"particle": ""}),
    ("pakino.", {"particle": ""}),
]


def _check_utterance_shape(res: Any, context: str) -> list[str]:
    """Verify validate_utterance return dict conforms to the locked public API."""
    errs: list[str] = []
    if not isinstance(res, dict):
        return [f"{context}: expected dict, got {type(res).__name__}"]
    missing = EXPECTED_UTTERANCE_KEYS - set(res.keys())
    if missing:
        errs.append(f"{context}: missing keys {sorted(missing)}")
        return errs
    if not isinstance(res["ok"], bool):
        errs.append(f"{context}: ok must be bool, got {type(res['ok']).__name__}")
    if not isinstance(res["reason"], str):
        errs.append(f"{context}: reason must be str, got {type(res['reason']).__name__}")
    if not isinstance(res["constructions"], list) or not all(isinstance(x, str) for x in res["constructions"]):
        errs.append(f"{context}: constructions must be list[str]")
    if not isinstance(res["clauses"], list) or not all(isinstance(x, dict) for x in res["clauses"]):
        errs.append(f"{context}: clauses must be list[dict]")
    if not isinstance(res["evidentials"], list) or not all(isinstance(x, str) for x in res["evidentials"]):
        errs.append(f"{context}: evidentials must be list[str]")
    if not isinstance(res["final_particle"], str):
        errs.append(f"{context}: final_particle must be str")
    if not isinstance(res["is_compact"], bool):
        errs.append(f"{context}: is_compact must be bool")
    if not isinstance(res["is_veiled"], bool):
        errs.append(f"{context}: is_veiled must be bool")
    return errs


def _check_positive_meta(res: dict[str, Any], meta: dict[str, Any], context: str) -> list[str]:
    """Check expected particle, evidentials, compact, and veiled flags on a positive case."""
    errs: list[str] = []
    if "particle" in meta and res["final_particle"] != meta["particle"]:
        errs.append(f"{context}: final_particle={res['final_particle']!r}, expected {meta['particle']!r}")
    if "evidentials" in meta and res["evidentials"] != meta["evidentials"]:
        errs.append(f"{context}: evidentials={res['evidentials']!r}, expected {meta['evidentials']!r}")
    if "evidential_set" in meta and set(res["evidentials"]) != meta["evidential_set"]:
        errs.append(f"{context}: set(evidentials)={set(res['evidentials'])!r}, expected {meta['evidential_set']!r}")
    exp_compact = meta.get("is_compact", False)
    if res["is_compact"] != exp_compact:
        errs.append(f"{context}: is_compact={res['is_compact']!r}, expected {exp_compact!r}")
    exp_veiled = meta.get("is_veiled", False)
    if res["is_veiled"] != exp_veiled:
        errs.append(f"{context}: is_veiled={res['is_veiled']!r}, expected {exp_veiled!r}")
    return errs


def _run_api_unit_checks(lexicon: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Run unit checks for SYLLABLES_93, load_lexicon, is_valid_name, Q&A, veiled, and compact."""
    checks: list[dict[str, Any]] = []

    def record(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    # 1. SYLLABLES_93
    syls = getattr(validator_v1, "SYLLABLES_93", None)
    record(
        "SYLLABLES_93_exact",
        isinstance(syls, list)
        and len(syls) == 93
        and syls == EXPECTED_SYLLABLES_93
        and "yi" not in syls
        and "wu" not in syls,
        f"len={len(syls) if isinstance(syls, list) else type(syls).__name__}",
    )

    # 2. load_lexicon default and explicit str/Path
    try:
        lex_default = validator_v1.load_lexicon()
        lex_str = validator_v1.load_lexicon(str(DEFAULT_DICT_CSV))
        lex_path = validator_v1.load_lexicon(DEFAULT_DICT_CSV)
        ok_lex = (
            isinstance(lex_default, dict)
            and len(lex_default) == 497
            and len(lex_str) == 497
            and len(lex_path) == 497
            and lex_default["bileti"]["type"] == "N"
            and lex_default["winiwo"]["type"] == "M"
            and lex_default["bekoru"]["type"] == "V"
            and lex_default["nachiwa"]["type"] == "NV"
            and lex_default["shoheme"]["type"] == "F"
        )
        record("load_lexicon_497", ok_lex, f"entries={len(lex_default)}")
    except Exception as exc:
        record("load_lexicon_497", False, repr(exc))

    # 3. is_valid_name positive and negative
    valid_names = ["mino", "tako", "lena", "zora", "soku", "pave", "chole", "shari"]
    invalid_names = ["", "mi", "pa", "mitaka", "shachoshu", "yino", "wupa", "payi", "wuza", "bileti", "gideshi", "redale", "MINO", "mi1", "ab"]
    name_errs: list[str] = []
    for n in valid_names:
        if validator_v1.is_valid_name(n, lexicon) is not True:
            name_errs.append(f"expected True for {n!r}")
    for n in invalid_names:
        if validator_v1.is_valid_name(n, lexicon) is not False:
            name_errs.append(f"expected False for {n!r}")
    record("is_valid_name", not name_errs, "; ".join(name_errs))

    # 4. validate_qa_pair positive & negative
    qa_pos = [
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko da.", "yes_no"),
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa shoheme bekoruko shoheme da.", "yes_no"),
        ("hoyokuga kicholuko ma.", "hoyokuga kicholuko da.", "yes_no"),
        ("sikuzega hoyokuga gepenako ma.", "sikuzega hoyokuga gepenako da.", "yes_no"),
        ("ziruloga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko ka.", "wh"),
        ("choshehopa lufopiga bekoruko ma.", "biletiga gimivipa bekoruko ka.", "wh"),
        ("weveyode lufopiga hogawapa luweboko ma.", "biletiga hogawapa rofakode luweboko ka.", "wh"),
        ("bulopa lufopiga hoyokupa raguwako ma.", "biletiga hoyokupa raguwako bozugo; chobalaga chegepoko ka.", "wh"),
        ("zokirapa hituchipa lufopiga vusudoko ma.", "biletiga winiwopa hituchipa vusudoko ka.", "wh"),
        ("shodapupa gimivipa lufopiga yegeyeko ma.", "biletiga hufohapa gimivipa yegeyeko ka.", "wh"),
        ("futuva lufopiga chobalapa lukuyuko ma.", "biletiga fashokide chobalapa lukuyuko ka.", "wh"),
        ("movoli luraluga misowako ma.", "vozufi luraluga misowako ka.", "wh"),
    ]
    qa_neg = [
        ("lufopiga buzefepa bekoruko ka.", "biletiga buzefepa bekoruko da."),
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko ka."),
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko ma."),
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa shoheme bekoruko da."),
        ("ziruloga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko da."),
        ("ziruloga buzefepa bekoruko ma.", "ziruloga buzefepa bekoruko ka."),
        ("choshehopa lufopiga bekoruko ma.", "biletiga choshehopa bekoruko ka."),
        ("bulopa lufopiga hoyokupa raguwako ka.", "biletiga hoyokupa raguwako ka."),
        ("lufopiga buzefepa bekoruko ma.", "biletiga buzefepa bekoruko."),
        ("lufopiga buzefepa.", "biletiga buzefepa bekoruko da."),
    ]
    qa_errs: list[str] = []
    for q, a, expected_type in qa_pos:
        res = validator_v1.validate_qa_pair(q, a, lexicon)
        if not isinstance(res, dict) or not EXPECTED_QA_KEYS.issubset(res.keys()):
            qa_errs.append(f"bad qa return shape for {q!r}")
        elif not res["ok"] or res["qa_type"] != expected_type:
            qa_errs.append(f"qa_pos failed ({q!r}, {a!r}): got {res!r}, expected ok=True, qa_type={expected_type!r}")
    for q, a in qa_neg:
        res = validator_v1.validate_qa_pair(q, a, lexicon)
        if not isinstance(res, dict) or not EXPECTED_QA_KEYS.issubset(res.keys()):
            qa_errs.append(f"bad qa return shape for neg {q!r}")
        elif res["ok"]:
            qa_errs.append(f"qa_neg unexpectedly passed ({q!r}, {a!r}): {res!r}")
    record("validate_qa_pair", not qa_errs, "; ".join(qa_errs))

    # 5. encode_veiled & decode_veiled exact Spec 9.7 vectors + round-trips + errors
    veil_errs: list[str] = []
    try:
        c1 = validator_v1.encode_veiled("biletiga lufopipa shotumuko ka.", [17], "mino", lexicon)
        if c1 != "minoni redale; kupaguni poshadudi yachesena mi.":
            veil_errs.append(f"spec vector 1 encode mismatch: {c1!r}")
        d1 = validator_v1.decode_veiled(c1, [17], lexicon)
        if d1 != ("mino", "biletiga lufopipa shotumuko ka."):
            veil_errs.append(f"spec vector 1 decode mismatch: {d1!r}")

        c2 = validator_v1.encode_veiled("biletiga lufopipa shotumuko ka.", [3, 40, 11], "mino", lexicon)
        if c2 != "minoni redale; takokogo gesubana ludiluchu ko.":
            veil_errs.append(f"spec vector 2 encode mismatch: {c2!r}")
        d2 = validator_v1.decode_veiled(c2, [3, 40, 11], lexicon)
        if d2 != ("mino", "biletiga lufopipa shotumuko ka."):
            veil_errs.append(f"spec vector 2 decode mismatch: {d2!r}")

        roundtrips = [
            ("fashokiga winiwoko ka.", [1], "lena"),
            ("biletiga hogawapa bipameko ka.", [92], "zora"),
            ("lufopiga buzefepa bekoruko ma.", [0], "tako"),
            ("seshogoga zusonopa hugufako shi.", [17, 92, 45, 3], "chole"),
            ("fomushiga shoheme lohoshako shoheme ka.", [25, 67, 89], "shari"),
        ]
        for pt, key, name in roundtrips:
            enc = validator_v1.encode_veiled(pt, key, name, lexicon)
            exp_enc = _independent_veiled_encrypt(pt, key, name)
            if enc != exp_enc:
                veil_errs.append(f"encode mismatch for {pt!r} key={key}: {enc!r} != {exp_enc!r}")
            v_res = validator_v1.validate_utterance(enc, lexicon)
            if not v_res["ok"] or not v_res["is_veiled"] or v_res["final_particle"] != "":
                veil_errs.append(f"encoded veiled failed validate_utterance: {enc!r} -> {v_res!r}")
            dec_name, dec_pt = validator_v1.decode_veiled(enc, key, lexicon)
            if (dec_name, dec_pt) != (name, pt):
                veil_errs.append(f"decode mismatch: {(dec_name, dec_pt)!r} != {(name, pt)!r}")

        # Wrong key decode must raise ValueError
        try:
            validator_v1.decode_veiled("minoni redale; kupaguni poshadudi yachesena mi.", [18], lexicon)
            veil_errs.append("wrong key decode did not raise ValueError")
        except ValueError:
            pass

        # Negative ValueError cases for encode_veiled
        bad_enc_calls = [
            ("biletiga lufopipa shotumuko ka.", [], "mino"),
            ("biletiga lufopipa shotumuko ka.", ["bad"], "mino"),
            ("biletiga lufopipa shotumuko ka.", [True], "mino"),
            ("biletiga lufopipa shotumuko ka.", [17], "mi"),
            ("biletiga lufopipa shotumuko ka.", [17], "bileti"),
            ("biletiga lufopipa shotumuko ka.", [17], "yino"),
            ("biletiga misowako kuvela; lufopiga vigewako ka.", [17], "mino"),
            ("minoni redale; kupaguni poshadudi yachesena mi.", [17], "mino"),
            ("biletiga lufopipa shotumuko.", [17], "mino"),
        ]
        for pt, key, name in bad_enc_calls:
            try:
                validator_v1.encode_veiled(pt, key, name, lexicon)  # type: ignore[arg-type]
                veil_errs.append(f"encode_veiled did not raise ValueError for ({pt!r}, {key!r}, {name!r})")
            except ValueError:
                pass

        # Negative ValueError cases for decode_veiled
        bad_dec_calls = [
            ("minoni redale; kupaguni poshadudi yachesena mi.", []),
            ("minoga redale; kupaguni poshadudi yachesena mi.", [17]),
            ("minoni redale kupaguni poshadudi yachesena mi.", [17]),
            ("minoni redale; yipagu wupamu.", [17]),
            ("minoni redale; xqzv abc.", [17]),
        ]
        for veiled_s, key in bad_dec_calls:
            try:
                validator_v1.decode_veiled(veiled_s, key, lexicon)
                veil_errs.append(f"decode_veiled did not raise ValueError for ({veiled_s!r}, {key!r})")
            except ValueError:
                pass
    except Exception as exc:
        veil_errs.append(f"unexpected exception: {exc!r}")
    record("veiled_encode_decode", not veil_errs, "; ".join(veil_errs))

    # 6. expand_compact & compress_compact round-trips + errors
    compact_errs: list[str] = []
    compact_pairs = [
        (
            "zuchema winiwo fashokiga bofeshapa bekoruko ka.",
            "winiwoga fashokiga bofeshapa bekoruko ka.",
        ),
        (
            "zuchema winiwo hucheli fashokiga bofeshapa bekoruko ka.",
            "winiwoga hucheliga fashokiga bofeshapa bekoruko ka.",
        ),
        (
            "zuchema biletiga fogahepa shoheme zonaduko ka.",
            "biletiga fogahepa shoheme zonaduko shoheme ka.",
        ),
        (
            "zuchema winiwo fashokiga winiwo bofeshapa shoheme bekoruko ka.",
            "winiwoga fashokiga winiwopa bofeshapa shoheme bekoruko shoheme ka.",
        ),
        (
            "zuchema winiwo fashokiga bofeshapa shoheme bekoruko bozugo; hucheli zarifega hoyokupa vafopoko ka.",
            "winiwoga fashokiga bofeshapa shoheme bekoruko shoheme bozugo; hucheliga zarifega hoyokupa vafopoko ka.",
        ),
        (
            "zuchema showino hufoha polipopa biletiga gumuzuko ka.",
            "showinopa hufohapa polipopa biletiga gumuzuko ka.",
        ),
        (
            "zuchema biletiga hufoha wazuse rovotepa badusako ka.",
            "biletiga hufohapa wazusepa rovotepa badusako ka.",
        ),
        (
            "zuchema fashokiga shoheme winiwoko ka.",
            "fashokiga shoheme winiwoko shoheme ka.",
        ),
        (
            "zuchema winiwo hoyokuga gideshi; winiwo hoyokuga gepenako ka.",
            "winiwoga hoyokuga gideshi; winiwoga hoyokuga gepenako ka.",
        ),
        (
            "zuchema pugule, sezoche makewega lufopipa shotumuko ka.",
            "pugulega, sezochega makewega lufopipa shotumuko ka.",
        ),
        (
            "zuchema biletiga gimivipa shoheme bekoruko, bevukeko ka.",
            "biletiga gimivipa shoheme bekoruko, bevukeko shoheme ka.",
        ),
        (
            "zuchema fashokiga gimivide shoheme gichuboko zigobiko ka.",
            "fashokiga gimivide shoheme gichuboko zigobiko shoheme ka.",
        ),
    ]
    try:
        for comp_s, full_s in compact_pairs:
            exp_out = validator_v1.expand_compact(comp_s, lexicon)
            if exp_out != full_s:
                compact_errs.append(f"expand_compact mismatch: {exp_out!r} != {full_s!r}")
            comp_out = validator_v1.compress_compact(full_s, lexicon)
            if comp_out != comp_s:
                compact_errs.append(f"compress_compact mismatch: {comp_out!r} != {comp_s!r}")
            # Verify expanded is valid non-compact and compressed is valid compact
            v_exp = validator_v1.validate_utterance(exp_out, lexicon)
            v_cmp = validator_v1.validate_utterance(comp_out, lexicon)
            if not v_exp["ok"] or v_exp["is_compact"]:
                compact_errs.append(f"expanded invalid or marked compact: {exp_out!r} -> {v_exp!r}")
            if not v_cmp["ok"] or not v_cmp["is_compact"]:
                compact_errs.append(f"compressed invalid or not marked compact: {comp_out!r} -> {v_cmp!r}")

        for bad_comp in [
            "winiwoga fashokiga bofeshapa bekoruko ka.",
            "zuchema biletiga fogahepa shoheme zonaduko shoheme ka.",
            "zuchema winiwo fashoki bofeshapa bekoruko ka.",
            "zuchema.",
        ]:
            try:
                validator_v1.expand_compact(bad_comp, lexicon)
                compact_errs.append(f"expand_compact did not raise ValueError on {bad_comp!r}")
            except ValueError:
                pass

        for bad_full in [
            "zuchema winiwo fashokiga bofeshapa bekoruko ka.",
            "winiwo fashokiga bofeshapa bekoruko ka.",
            "minoni redale; kupaguni poshadudi yachesena mi.",
            "nomaki.",
        ]:
            try:
                validator_v1.compress_compact(bad_full, lexicon)
                compact_errs.append(f"compress_compact did not raise ValueError on {bad_full!r}")
            except ValueError:
                pass
    except Exception as exc:
        compact_errs.append(f"unexpected exception: {exc!r}")
    record("compact_expand_compress", not compact_errs, "; ".join(compact_errs))

    passed_count = sum(1 for c in checks if c["passed"])
    return {
        "total": len(checks),
        "passed": passed_count,
        "failed": len(checks) - passed_count,
        "checks": checks,
    }


def run_all_tests(dict_csv: Path = DEFAULT_DICT_CSV) -> dict[str, Any]:
    """Execute the full golden test suite and return a structured JSON-serializable report."""
    if IMPORT_ERROR is not None or validator_v1 is None:
        return {
            "passed": False,
            "import_error": repr(IMPORT_ERROR),
            "api_checks": {"total": 0, "passed": 0, "failed": 1, "checks": []},
            "families": {},
            "spec_examples": {"total": 0, "passed": 0, "failed": 0, "failures": []},
            "dictionary_examples": {"total": 0, "passed": 0, "failed": 0, "failures": []},
        }

    lexicon = validator_v1.load_lexicon(dict_csv)
    api_report = _run_api_unit_checks(lexicon)

    # 1. Golden vectors across all 12 families
    families_report: dict[str, Any] = {}
    all_families_ok = True
    for fam, buckets in GOLDEN_VECTORS.items():
        pos_list = buckets["positive"]
        neg_list = buckets["negative"]
        pos_passed = 0
        neg_passed = 0
        failures: list[dict[str, Any]] = []

        for sent, meta in pos_list:
            res = validator_v1.validate_utterance(
                sent, lexicon, allow_reserved=meta.get("allow_reserved")
            )
            errs = _check_utterance_shape(res, f"{fam}:pos:{sent}")
            if not errs and not res["ok"]:
                errs.append(f"expected ok=True, got ok=False ({res['reason']})")
            if not errs:
                errs.extend(_check_positive_meta(res, meta, f"{fam}:pos:{sent}"))
            if errs:
                failures.append({"polarity": "positive", "sentence": sent, "errors": errs})
            else:
                pos_passed += 1

        for sent, meta in neg_list:
            res = validator_v1.validate_utterance(
                sent, lexicon, allow_reserved=meta.get("allow_reserved")
            )
            errs = _check_utterance_shape(res, f"{fam}:neg:{sent}")
            if not errs and res["ok"]:
                errs.append(f"expected ok=False, got ok=True ({res['reason']})")
            if errs:
                failures.append({"polarity": "negative", "sentence": sent, "errors": errs})
            else:
                neg_passed += 1

        fam_ok = pos_passed == len(pos_list) and neg_passed == len(neg_list)
        if not fam_ok:
            all_families_ok = False
        families_report[fam] = {
            "positive_total": len(pos_list),
            "positive_passed": pos_passed,
            "negative_total": len(neg_list),
            "negative_passed": neg_passed,
            "passed": fam_ok,
            "failures": failures,
        }

    # 2. Core spec inline examples + Appendix A
    spec_failures: list[dict[str, Any]] = []
    spec_passed = 0
    for sent, meta in SPEC_EXAMPLES:
        res = validator_v1.validate_utterance(
            sent, lexicon, allow_reserved=meta.get("allow_reserved")
        )
        errs = _check_utterance_shape(res, f"spec:{sent}")
        if not errs and not res["ok"]:
            errs.append(f"spec example failed: {res['reason']}")
        if not errs:
            errs.extend(_check_positive_meta(res, meta, f"spec:{sent}"))
        if errs:
            spec_failures.append({"sentence": sent, "errors": errs})
        else:
            spec_passed += 1

    # 3. Exhaustive 497/497 talezo_dictionary_v1_0_en.csv example sweep
    dict_failures: list[dict[str, Any]] = []
    dict_total = 0
    dict_passed = 0
    with dict_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            dict_total += 1
            word = row["word"].strip()
            ex = row["example"].strip()
            res = validator_v1.validate_utterance(ex, lexicon)
            errs = _check_utterance_shape(res, f"dict:{word}")
            if not errs and not res["ok"]:
                errs.append(f"dictionary example failed ({res['reason']}): {ex!r}")
            if errs:
                dict_failures.append({"word": word, "example": ex, "errors": errs})
            else:
                dict_passed += 1

    overall_passed = (
        api_report["failed"] == 0
        and all_families_ok
        and len(spec_failures) == 0
        and dict_total == 497
        and len(dict_failures) == 0
    )

    return {
        "passed": overall_passed,
        "api_checks": api_report,
        "families": families_report,
        "spec_examples": {
            "total": len(SPEC_EXAMPLES),
            "passed": spec_passed,
            "failed": len(spec_failures),
            "failures": spec_failures,
        },
        "dictionary_examples": {
            "total": dict_total,
            "passed": dict_passed,
            "failed": len(dict_failures),
            "failures": dict_failures,
        },
    }


def print_summary(report: dict[str, Any]) -> None:
    """Print concise human-readable test summary."""
    status = "PASS" if report["passed"] else "FAIL"
    print(f"[{status}] Golden vector suite")
    if "import_error" in report:
        print(f"  Import error: {report['import_error']}")
        return

    api = report["api_checks"]
    print(f"  API unit checks: {api['passed']}/{api['total']}")
    for c in api["checks"]:
        if not c["passed"]:
            print(f"    FAIL {c['check']}: {c['detail']}")

    for fam, fdata in report["families"].items():
        tag = "OK" if fdata["passed"] else "FAIL"
        print(
            f"  [{tag}] {fam:18s} pos={fdata['positive_passed']}/{fdata['positive_total']} "
            f"neg={fdata['negative_passed']}/{fdata['negative_total']}"
        )
        for fail in fdata["failures"][:5]:
            print(f"    {fail['polarity']}: {fail['sentence']!r} -> {fail['errors']}")

    sp = report["spec_examples"]
    print(f"  Core spec examples: {sp['passed']}/{sp['total']}")
    for fail in sp["failures"][:5]:
        print(f"    FAIL spec: {fail['sentence']!r} -> {fail['errors']}")

    de = report["dictionary_examples"]
    print(f"  Dictionary examples: {de['passed']}/{de['total']}")
    for fail in de["failures"][:5]:
        print(f"    FAIL dict ({fail['word']}): {fail['example']!r} -> {fail['errors']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Golden test suite for evaluation/validator.py")
    parser.add_argument(
        "--dict",
        type=Path,
        default=DEFAULT_DICT_CSV,
        help="Path to talezo_dictionary_v1_0_en.csv",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=None,
        help="Optional path to write structured JSON report",
    )
    args = parser.parse_args(argv)
    report = run_all_tests(dict_csv=args.dict)
    print_summary(report)
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
