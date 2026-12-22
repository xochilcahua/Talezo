"""E0: Real-word pipeline ceiling calibration across all 6 receiver languages.

Renders 50 common real content words per language (10 lists of 5 words) using Kokoro's
native voice for each language, decodes via mlx-whisper (tiny, small, large-v3-turbo)
at clean and room_10db (unprimed + primed), maps transcripts to the 25-phoneme space,
and evaluates lexicon-constrained Viterbi segmentation accuracy to set the E2/E7 floor.
"""
from pathlib import Path
import json
import re
import time
import unicodedata
import numpy as np
import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from kokoro import KModel, KPipeline

from audio_channel import apply_channel, resample_to_16k
from decoder import align_sequences, build_lexicon_arrays, unit_costs, viterbi_segment_stream, word_sequence_accuracy
from g2p_mapper import PHONEME_TO_ID, ipa_to_25, save_mapping_table, transcript_to_25, transcript_to_ipa
from whisper_runner import RECEIVER_LANGS, WHISPER_REPOS, transcribe_whisper

LAB_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = LAB_DIR / "eval_results" / "e0"
KOKORO_REPO = "hexgrad/Kokoro-82M"
SEED = 42

NATIVE_VOICES = {
    "en": "af_heart",
    "es": "ef_dora",
    "fr": "ff_siwis",
    "it": "if_sara",
    "ja": "jf_alpha",
    "zh": "zf_xiaobei",
}

# 50 common, concrete, distinct real words per receiver language
REAL_WORDS = {
    "en": [
        "water", "paper", "music", "river", "table", "stone", "light", "garden", "window", "market",
        "silver", "planet", "forest", "bridge", "winter", "summer", "morning", "shadow", "mirror", "bottle",
        "hammer", "basket", "candle", "island", "castle", "desert", "pocket", "ladder", "button", "pencil",
        "orange", "butter", "coffee", "pepper", "apple", "banana", "lemon", "melon", "carrot", "onion",
        "tiger", "rabbit", "monkey", "turtle", "eagle", "salmon", "spider", "donkey", "camel", "dolphin",
    ],
    "es": [
        "agua", "papel", "musica", "rio", "mesa", "piedra", "luz", "jardin", "ventana", "mercado",
        "plata", "planeta", "bosque", "puente", "invierno", "verano", "manana", "sombra", "espejo", "botella",
        "martillo", "canasta", "vela", "isla", "castillo", "desierto", "bolsillo", "escalera", "boton", "lapiz",
        "naranja", "manteca", "cafe", "pimienta", "manzana", "platano", "limon", "melon", "cebolla", "tomate",
        "tigre", "conejo", "mono", "tortuga", "aguila", "salmon", "arana", "burro", "camello", "delfin",
    ],
    "fr": [
        "soleil", "papier", "musique", "riviere", "table", "pierre", "lumiere", "jardin", "fenetre", "marche",
        "argent", "planete", "foret", "maison", "hiver", "automne", "matin", "ombre", "miroir", "bouteille",
        "marteau", "panier", "bougie", "montagne", "chateau", "desert", "poche", "echelle", "bouton", "crayon",
        "orange", "beurre", "chocolat", "poivre", "pomme", "banane", "citron", "melon", "carotte", "oignon",
        "tigre", "lapin", "singe", "tortue", "aigle", "saumon", "cheval", "mouton", "chameau", "dauphin",
    ],
    "it": [
        "acqua", "carta", "musica", "fiume", "tavolo", "pietra", "luce", "giardino", "finestra", "mercato",
        "argento", "pianeta", "foresta", "ponte", "inverno", "estate", "mattina", "ombra", "specchio", "bottiglia",
        "martello", "cestino", "candela", "isola", "castello", "deserto", "tasca", "scala", "bottone", "matita",
        "arancia", "burro", "cioccolato", "pepe", "mela", "banana", "limone", "melone", "carota", "cipolla",
        "tigre", "coniglio", "scimmia", "tartaruga", "aquila", "salmone", "cavallo", "pecora", "cammello", "delfino",
    ],
    "ja": [
        "みず", "かみ", "おんがく", "かわ", "つくえ", "いし", "ひかり", "にわ", "まど", "いちば",
        "ぎん", "ほし", "もり", "はし", "ふゆ", "なつ", "あさ", "かげ", "かがみ", "びん",
        "かなづち", "かご", "ろうそく", "しま", "しろ", "さばく", "ぽけっと", "はしご", "ぼたん", "えんぴつ",
        "みかん", "ばたー", "こーひー", "こしょう", "りんご", "ばなな", "れもん", "めろん", "にんじん", "たまねぎ",
        "とら", "うさぎ", "さる", "かめ", "わし", "さけ", "うま", "ひつじ", "らくだ", "いるか",
    ],
    "zh": [
        "水果", "纸张", "音乐", "河流", "桌子", "石头", "阳光", "花园", "窗户", "市场",
        "银子", "行星", "森林", "大桥", "冬天", "夏天", "早晨", "影子", "镜子", "瓶子",
        "锤子", "篮子", "蜡烛", "海岛", "城堡", "沙漠", "口袋", "梯子", "纽扣", "铅笔",
        "橘子", "黄油", "咖啡", "胡椒", "苹果", "香蕉", "柠檬", "西瓜", "萝卜", "洋葱",
        "老虎", "兔子", "猴子", "乌龟", "老鹰", "三文鱼", "骏马", "绵羊", "骆驼", "海豚",
    ],
}


def ipa_to_kokoro_safe(ipa: str, kokoro_vocab: set[str]) -> str:
    """Normalize espeak IPA (NFKD so ä->a, o̞->o, e̞->e) into Kokoro's verified 114-token vocab."""
    s = re.sub(r"\([a-z\-]+\)", " ", ipa)
    s = unicodedata.normalize("NFKD", s)
    # Strip combining marks except nasal tilde (U+0303)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn" or ch == "\u0303")
    s = (
        s.replace("tʃ", "ʧ")
        .replace("dʒ", "ʤ")
        .replace("tɕ", "ʨ")
        .replace("dʑ", "ʥ")
        .replace("ts", "ʦ")
        .replace("ph", "pʰ")
        .replace("th", "tʰ")
        .replace("kh", "kʰ")
        .replace("g", "ɡ")
        .replace("ˈ", "")
        .replace("ˌ", "")
    )
    return "".join(ch for ch in s if ch in kokoro_vocab).strip()


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    save_mapping_table(LAB_DIR / "eval_results" / "g2p_to_25.json")

    with open(LAB_DIR / "kokoro_config.json", "r", encoding="utf-8") as f:
        kokoro_vocab = set(json.load(f)["vocab"].keys())

    print("Loading Kokoro-82M and 6 native voices (including zf_xiaobei for E0)...")
    model = KModel(repo_id=KOKORO_REPO).to("cpu").eval()
    voice_packs = {}
    for lang, v in NATIVE_VOICES.items():
        vp = hf_hub_download(repo_id=KOKORO_REPO, filename=f"voices/{v}.pt")
        voice_packs[lang] = torch.load(vp, weights_only=True, map_location="cpu")

    # Pre-render 10 lists of 5 real words per language (60 clean clips total)
    rendered = []
    for lang in RECEIVER_LANGS:
        words = REAL_WORDS[lang]
        # Build language's 50-word lexicon in 25-phoneme IDs
        lex_p25 = []
        word_kokoro = []
        for w in words:
            ipa = transcript_to_ipa(w, lang)
            p25 = ipa_to_25(ipa)
            if not p25:
                p25 = ["a"]
            lex_p25.append([PHONEME_TO_ID[p] for p in p25])
            word_kokoro.append(ipa_to_kokoro_safe(ipa, kokoro_vocab))

        lex_mat, lex_lens = build_lexicon_arrays(lex_p25)
        prompt_text = ", ".join(words)

        for list_idx in range(10):
            idxs = list(range(list_idx * 5, list_idx * 5 + 5))
            ps = ", ".join(word_kokoro[i] for i in idxs) + "."
            torch.manual_seed(SEED)
            out = KPipeline.infer(model, ps, voice_packs[lang], speed=1.0)
            audio_16k = resample_to_16k(out.audio.detach().cpu().numpy().astype(np.float32))
            ref_p25 = [p for i in idxs for p in [list(PHONEME_TO_ID.keys())[pid] for pid in lex_p25[i]]]
            rendered.append(
                {
                    "lang": lang,
                    "voice": NATIVE_VOICES[lang],
                    "list_idx": list_idx,
                    "word_idxs": idxs,
                    "words": [words[i] for i in idxs],
                    "kokoro_ps": ps,
                    "ref_p25": ref_p25,
                    "audio_16k": audio_16k,
                    "lex_mat": lex_mat,
                    "lex_lens": lex_lens,
                    "prompt_text": prompt_text,
                }
            )
    print(f"Rendered {len(rendered)} native real-word lists across 6 languages.")

    sub_c, del_c, ins_c = unit_costs(25)
    rows = []
    t0 = time.time()

    for size in ["tiny", "small", "large-v3-turbo"]:
        print(f"\n--- Evaluating Whisper size: {size} ---")
        for cond in ["clean", "room_10db"]:
            for primed in [False, True]:
                for item in rendered:
                    clip_key = f"e0_{item['lang']}_{item['list_idx']}"
                    wav = apply_channel(item["audio_16k"], cond, clip_key, base_seed=SEED)
                    prompt = item["prompt_text"] if primed else None
                    text, hyp_p25 = transcribe_whisper(wav, size=size, lang=item["lang"], initial_prompt=prompt)
                    al = align_sequences(item["ref_p25"], hyp_p25)
                    hyp_ids = np.array([PHONEME_TO_ID[p] for p in hyp_p25], dtype=np.int32)
                    dec_words = viterbi_segment_stream(
                        hyp_ids, item["lex_mat"], item["lex_lens"], sub_c, del_c, ins_c, word_penalty=0.25
                    ).tolist()
                    w_acc = word_sequence_accuracy(item["word_idxs"], dec_words)
                    rows.append(
                        {
                            "lang": item["lang"],
                            "voice": item["voice"],
                            "whisper_size": size,
                            "condition": cond,
                            "primed": primed,
                            "list_idx": item["list_idx"],
                            "per": round(al["per"], 4),
                            "subs": al["subs"],
                            "dels": al["dels"],
                            "ins": al["ins"],
                            "word_acc": round(w_acc, 4),
                            "transcript": text,
                            "ref_words": " ".join(item["words"]),
                        }
                    )
                sub_df = pd.DataFrame([r for r in rows if r["whisper_size"] == size and r["condition"] == cond and r["primed"] == primed])
                by_lang = sub_df.groupby("lang")["word_acc"].mean() * 100
                summary_str = " ".join(f"{k}:{v:4.1f}%" for k, v in by_lang.items())
                print(f"  {cond:9s} | primed={str(primed):5s} | {summary_str}")

    df = pd.DataFrame(rows)
    df.to_csv(RESULTS_DIR / "e0_results.csv", index=False)

    # Compute primary calibration ceiling (large-v3-turbo, room_10db, primed)
    cal = df[(df["whisper_size"] == "large-v3-turbo") & (df["condition"] == "room_10db") & (df["primed"] == True)]
    ceil_by_lang = (cal.groupby("lang")["word_acc"].mean()).to_dict()
    c_min = float(min(ceil_by_lang.values()))
    locked_floor = float(min(0.90, 0.95 * c_min))

    summary = {
        "elapsed_s": round(time.time() - t0, 1),
        "ceiling_by_lang_room10db_primed_turbo": {k: round(v, 4) for k, v in ceil_by_lang.items()},
        "worst_lang_ceiling": round(c_min, 4),
        "locked_e2_e7_floor": round(locked_floor, 4),
    }
    (RESULTS_DIR / "e0_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n=== E0 CALIBRATION SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
