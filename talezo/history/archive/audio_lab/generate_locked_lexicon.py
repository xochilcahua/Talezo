"""Generate the locked 500-word C_V_none lexicon (D13 locked + D17 spelling):
- Inventory: 19 consonants (ŋ dropped as coda-only) + 5 vowels = 24 active phonemes
- Syllable shape: pure CV, 3 syllables per word (CV-CV-CV)
- Selection: greedy max-min sampling under E1 confusion-weighted edit distance
- Orthography: D17 bare phonemic ASCII digraphs (ch, sh, g, y)
"""
from pathlib import Path
import json
import random
import numpy as np
import pandas as pd

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from decoder import weighted_edit_distance
from g2p_mapper import CONSONANTS_20, PHONEME_TO_ID, VOWELS_5

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = ROOT_DIR / "audition_lab" / "eval_results"

# Locked D13 inventory: 19C + 5V (ŋ dropped); homorganic glide+vowel CV bans (ji/yi, wu)
CONSONANTS_19 = [c for c in CONSONANTS_20 if c != "ŋ"]
BANNED_CV = {"ji", "wu"}
MAP_D17 = {"ʧ": "ch", "ʃ": "sh", "ɡ": "g", "j": "y"}

_KATA_CV = {
    ("p","a"):"パ",("p","e"):"ペ",("p","i"):"ピ",("p","o"):"ポ",("p","u"):"プ",
    ("b","a"):"バ",("b","e"):"ベ",("b","i"):"ビ",("b","o"):"ボ",("b","u"):"ブ",
    ("t","a"):"タ",("t","e"):"テ",("t","i"):"ティ",("t","o"):"ト",("t","u"):"トゥ",
    ("d","a"):"ダ",("d","e"):"デ",("d","i"):"ディ",("d","o"):"ド",("d","u"):"ドゥ",
    ("k","a"):"カ",("k","e"):"ケ",("k","i"):"キ",("k","o"):"コ",("k","u"):"ク",
    ("ɡ","a"):"ガ",("ɡ","e"):"ゲ",("ɡ","i"):"ギ",("ɡ","o"):"ゴ",("ɡ","u"):"グ",
    ("ʧ","a"):"チャ",("ʧ","e"):"チェ",("ʧ","i"):"チ",("ʧ","o"):"チョ",("ʧ","u"):"チュ",
    ("m","a"):"マ",("m","e"):"メ",("m","i"):"ミ",("m","o"):"モ",("m","u"):"ム",
    ("n","a"):"ナ",("n","e"):"ネ",("n","i"):"ニ",("n","o"):"ノ",("n","u"):"ヌ",
    ("f","a"):"ファ",("f","e"):"フェ",("f","i"):"フィ",("f","o"):"フォ",("f","u"):"フ",
    ("v","a"):"ヴァ",("v","e"):"ヴェ",("v","i"):"ヴィ",("v","o"):"ヴォ",("v","u"):"ヴ",
    ("s","a"):"サ",("s","e"):"セ",("s","i"):"スィ",("s","o"):"ソ",("s","u"):"ス",
    ("z","a"):"ザ",("z","e"):"ゼ",("z","i"):"ズィ",("z","o"):"ゾ",("z","u"):"ズ",
    ("ʃ","a"):"シャ",("ʃ","e"):"シェ",("ʃ","i"):"シ",("ʃ","o"):"ショ",("ʃ","u"):"シュ",
    ("h","a"):"ハ",("h","e"):"ヘ",("h","i"):"ヒ",("h","o"):"ホ",("h","u"):"フ",
    ("l","a"):"ラ",("l","e"):"レ",("l","i"):"リ",("l","o"):"ロ",("l","u"):"ル",
    ("r","a"):"ラ",("r","e"):"レ",("r","i"):"リ",("r","o"):"ロ",("r","u"):"ル",
    ("j","a"):"ヤ",("j","e"):"イェ",("j","i"):"イ",("j","o"):"ヨ",("j","u"):"ユ",
    ("w","a"):"ワ",("w","e"):"ウェ",("w","i"):"ウィ",("w","o"):"ウォ",("w","u"):"ウ",
}


def spell_d17(sylls: list[str]) -> str:
    return "".join(MAP_D17.get(ch, ch) for s in sylls for ch in s)


def spell_katakana(sylls: list[str]) -> str:
    return "".join(_KATA_CV[(s[0], s[1])] for s in sylls)


def apply_stress(sylls: list[str], idx: int) -> str:
    out = []
    for i, s in enumerate(sylls):
        out.append(s[0] + "ˈ" + s[1] if i == idx else s)
    return "".join(out)


def main() -> None:
    # Load E1 mean confusion costs across the 6 receivers
    costs = json.loads((RESULTS_DIR / "e1" / "e1_confusion_costs.json").read_text(encoding="utf-8"))
    rxs = ["en", "es", "fr", "it", "ja", "zh"]
    sub_c = np.mean([np.array(costs[r]["sub_cost"], dtype=np.float32) for r in rxs], axis=0).astype(np.float32)
    del_c = np.mean([np.array(costs[r]["del_cost"], dtype=np.float32) for r in rxs], axis=0).astype(np.float32)
    ins_c = np.mean([np.array(costs[r]["ins_cost"], dtype=np.float32) for r in rxs], axis=0).astype(np.float32)

    # Generate candidate pool of 6,000 3-syllable CV words (no immediate duplicate syllable)
    rng = random.Random(42)
    pool = []
    seen = set()
    while len(pool) < 6000:
        s1 = rng.choice(CONSONANTS_19) + rng.choice(VOWELS_5)
        s2 = rng.choice(CONSONANTS_19) + rng.choice(VOWELS_5)
        s3 = rng.choice(CONSONANTS_19) + rng.choice(VOWELS_5)
        if s1 in BANNED_CV or s2 in BANNED_CV or s3 in BANNED_CV:
            continue
        if s1 == s2 or s2 == s3:
            continue
        # Also avoid identical adjacent consonants across syllables (e.g. pa-pi) for acoustic clarity
        if s1[0] == s2[0] or s2[0] == s3[0]:
            continue
        key = s1 + s2 + s3
        if key in seen:
            continue
        seen.add(key)
        pool.append([s1, s2, s3])

    pool_arrs = [np.array([PHONEME_TO_ID[ch] for s in w for ch in s], dtype=np.int32) for w in pool]

    # Greedy max-min sampling for N = 500 words
    N = 500
    selected = [0]
    min_dists = np.full(len(pool), 1e9, dtype=np.float64)
    for step in range(N):
        last_arr = pool_arrs[selected[-1]]
        for i in range(len(pool)):
            if min_dists[i] <= 0.0:
                continue
            d = float(weighted_edit_distance(last_arr, len(last_arr), pool_arrs[i], 0, len(pool_arrs[i]), sub_c, del_c, ins_c))
            if d < min_dists[i]:
                min_dists[i] = d
        min_dists[selected[-1]] = -1.0
        if step + 1 < N:
            nxt = int(np.argmax(min_dists))
            selected.append(nxt)

    # Compute exact pairwise minimum E1 distance among the 500 selected words
    sel_words = [pool[i] for i in selected]
    sel_arrs = [pool_arrs[i] for i in selected]
    nn_dists = []
    for i in range(N):
        best = 1e9
        for j in range(N):
            if i == j:
                continue
            d = float(weighted_edit_distance(sel_arrs[i], len(sel_arrs[i]), sel_arrs[j], 0, len(sel_arrs[j]), sub_c, del_c, ins_c))
            if d < best:
                best = d
        nn_dists.append(best)

    rows = []
    for wid, (sylls, nnd) in enumerate(zip(sel_words, nn_dists)):
        rows.append(
            {
                "word_id": wid,
                "spelling": spell_d17(sylls),
                "ipa_unstressed": "".join(sylls),
                "ipa_initial": apply_stress(sylls, 0),
                "ipa_medial": apply_stress(sylls, 1),
                "ipa_final": apply_stress(sylls, 2),
                "katakana": spell_katakana(sylls),
                "syll_1": sylls[0],
                "syll_2": sylls[1],
                "syll_3": sylls[2],
                "min_e1_dist": round(float(nnd), 3),
            }
        )

    df = pd.DataFrame(rows)
    assert df["spelling"].nunique() == N, "Spelling collision!"
    assert not any("ŋ" in s for s in df["ipa_unstressed"]), "ŋ found!"
    assert not any(s in BANNED_CV for col in ("syll_1", "syll_2", "syll_3") for s in df[col]), "Banned CV found!"

    df.to_csv(ROOT_DIR / "lexicon_500.csv", index=False)
    (ROOT_DIR / "lexicon_500.json").write_text(
        json.dumps(
            {
                "grammar": "C_V_none",
                "n_words": N,
                "n_syllables": 3,
                "locked_stress": "medial",
                "inventory_consonants_19": CONSONANTS_19,
                "inventory_vowels_5": VOWELS_5,
                "dropped_phonemes": ["ŋ"],
                "banned_cv_syllables": sorted(BANNED_CV),
                "orthography": "D17_bare_digraphs",
                "min_pairwise_e1_dist": round(float(min(nn_dists)), 3),
                "median_nn_e1_dist": round(float(np.median(nn_dists)), 3),
                "words": rows,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Generated locked 500-word C_V_none lexicon: {ROOT_DIR / 'lexicon_500.csv'}")
    print(f"Unique spellings: {df['spelling'].nunique()}/500 | Min NN E1 dist: {min(nn_dists):.3f} | Median NN E1 dist: {np.median(nn_dists):.3f}")
    print("First 15 words:", ", ".join(df["spelling"].head(15).tolist()))


if __name__ == "__main__":
    main()
