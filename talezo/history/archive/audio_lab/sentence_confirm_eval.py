# %% cell 0
# # Conlang Confirmation Run (`conlang_confirm_eval.ipynb`)
# **One-click Colab Run-All** (`Runtime -> Run all`, T4/L4/A100 GPU).
# - Tests `P0` (baseline), `P1` (stressed particle), `P2` (comma before particle), and `N1` (`lakushe`) / `N2` (`sochibu`) for `not` on 33 sentences (13 T8 doubled + 20 stratified non-negated) × 6 senders × 6 receivers, `room_10db`, Whisper `large-v3-turbo`, hyphenated disjoint style prompt.
# - Checkpoints every `(variant, receiver)` block to `/content/drive/MyDrive/conlang_confirm_ckpt/` and resumes cleanly if re-run.
# - Outputs `/content/drive/MyDrive/conlang_confirm_results.zip` (CSVs + `confirm_summary.md` ≤ 20 lines).

# %% cell 1
# Cell 1: Config, Drive Mount, Dependencies, and Embedded Workspace Pack
import os, sys, io, time, json, math, base64, tarfile, zipfile, gc, subprocess, importlib.util
from pathlib import Path

SMOKE_TEST = False
CKPT_DIR_NAME = "conlang_confirm_ckpt"
RESULTS_ZIP_NAME = "conlang_confirm_results.zip"

# Part A offline winners (largest min E1 confusion cost among 104 reserved roots)
N1_CAND = {"word": "lakushe", "ipa": "lakˈuʃe", "ipa_plain": "lakuʃe", "kata": "ラクシェ"}
N2_CAND = {"word": "sochibu", "ipa": "soʧˈibu", "ipa_plain": "soʧibu", "kata": "ソチブ"}

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB and not SMOKE_TEST:
    from google.colab import drive
    drive.mount("/content/drive", force_remount=False)
    DRIVE_ROOT = Path("/content/drive/MyDrive")
else:
    DRIVE_ROOT = Path("/content/local_drive")
DRIVE_ROOT.mkdir(parents=True, exist_ok=True)
CKPT_DIR = DRIVE_ROOT / CKPT_DIR_NAME
CKPT_DIR.mkdir(parents=True, exist_ok=True)
WORK_DIR = Path("/content/confirm_work")
WORK_DIR.mkdir(parents=True, exist_ok=True)
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

def ensure_pkgs():
    pkgs = [
        ("kokoro", "kokoro==0.7.16"),
        ("phonemizer", "phonemizer"),
        ("espeakng_loader", "espeakng-loader"),
        ("pykakasi", "pykakasi"),
        ("numba", "numba"),
        ("transformers", "transformers>=4.49.0"),
        ("requests", "requests"),
    ]
    missing = []
    for mod, spec in pkgs:
        try:
            __import__(mod)
        except ImportError:
            missing.append(spec)
    if missing:
        k_specs = [m for m in missing if m.startswith("kokoro")]
        o_specs = [m for m in missing if not m.startswith("kokoro")]
        if o_specs:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + o_specs)
        if k_specs:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "munch", "loguru"])
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--ignore-requires-python", "--no-deps"] + k_specs)
    spec = importlib.util.find_spec("kokoro")
    if spec and spec.origin:
        ki = Path(spec.origin)
        kt = ki.read_text()
        if "from .pipeline import KPipeline" in kt:
            ki.write_text(kt.replace("from .pipeline import KPipeline", "# from .pipeline import KPipeline"))

ensure_pkgs()

# The embedded input pack was removed for the archive. Copy the files named in README.md into WORK_DIR.
print("Ready. CKPT_DIR:", CKPT_DIR, "| N1:", N1_CAND["word"], "| N2:", N2_CAND["word"])


# %% cell 2
# Cell 2: Build 33-Sentence Set (13 T8 + 20 Non-Negated), Variants (P0, P1, P2, N1, N2), Lexicons & Prompts
import re, collections
import numpy as np
import pandas as pd

import audio_channel
import decoder
import g2p_mapper

all_corpus = [json.loads(l) for l in open(WORK_DIR / "corpus_battery.jsonl", encoding="utf-8")]
df_seed = pd.read_csv(WORK_DIR / "lexicon_seed.csv")
df_lex500 = pd.read_csv(WORK_DIR / "lexicon_500.csv")
E1_COSTS = json.load(open(WORK_DIR / "e1_confusion_costs.json", encoding="utf-8"))

ROOT_KATA = dict(zip(df_lex500["spelling"], df_lex500["katakana"]))
SUFFIX_KATA = {"ga": "ガ", "pa": "パ", "ni": "ニ", "de": "デ", "ko": "コ", "ro": "ロ", "ki": "キ", "no": "ノ", "ri": "リ"}
PARTICLE_KATA = {"ka": "カ", "da": "ダ", "ma": "マ", "ya": "ヤ", "shi": "シ", "wa": "ワ"}
INTERJ_KATA = {"dariko": "ダリコ", "nomaki": "ノマキ", "pakino": "パキノ", "shinopa": "シノパ"}

ROLE_SUFFIXES = ["ga", "pa", "ni", "de"]
SOURCE_SUFFIXES = ["ko", "ro", "ki", "no", "ri"]
PARTICLES = ["ka", "da", "ma", "ya", "shi", "wa"]
INTERJECTIONS = ["dariko", "nomaki", "pakino", "shinopa"]
INTERJ_IPA = {"dariko": "dariko", "nomaki": "nomaki", "pakino": "pakino", "shinopa": "ʃinopa"}
SUFFIX_IPA = {"ga": "ɡa", "pa": "pa", "ni": "ni", "de": "de", "ko": "ko", "ro": "ro", "ki": "ki", "no": "no", "ri": "ri"}
PARTICLE_IPA = {"ka": "ka", "da": "da", "ma": "ma", "ya": "ja", "shi": "ʃi", "wa": "wa"}
PARTICLE_STRESSED = {"ka": "kˈa", "da": "dˈa", "ma": "mˈa", "ja": "jˈa", "ʃi": "ʃˈi", "wa": "wˈa"}

def word_to_25_ids(ipa_s: str) -> list[int]:
    return [g2p_mapper.PHONEME_TO_ID[p] for p in g2p_mapper.ipa_to_25(ipa_s)]

def tokenize_spelling(s: str) -> list[str]:
    return [tok for tok in re.sub(r"[.,;!?]", " ", s).split() if tok]

def build_decoder_lexicon(not_word="shoheme", not_ipa_plain="ʃoheme", not_kata="ショヘメ"):
    entries, seen = [], set()
    for _, row in df_seed.iterrows():
        cls = str(row["class"]).strip()
        if cls not in ("N", "M", "V", "NV", "F"):
            continue
        rt = str(row["spelling"]).strip()
        rt_ipa = str(row["ipa_stressed"]).replace("ˈ", "").replace("ˌ", "").strip()
        rt_kata = ROOT_KATA.get(rt, rt)
        if rt == "shoheme":
            rt, rt_ipa, rt_kata = not_word, not_ipa_plain, not_kata
        if cls in ("N", "M", "NV"):
            for suf in ROLE_SUFFIXES:
                w = rt + suf
                if w not in seen:
                    seen.add(w)
                    entries.append({"word": w, "root": rt, "suffix": suf, "kind": "noun_role",
                                    "ph_ids": word_to_25_ids(rt_ipa + SUFFIX_IPA[suf]), "kata": rt_kata + SUFFIX_KATA[suf]})
        if cls in ("V", "NV"):
            for suf in SOURCE_SUFFIXES:
                w = rt + suf
                if w not in seen:
                    seen.add(w)
                    entries.append({"word": w, "root": rt, "suffix": suf, "kind": "verb_source",
                                    "ph_ids": word_to_25_ids(rt_ipa + SUFFIX_IPA[suf]), "kata": rt_kata + SUFFIX_KATA[suf]})
        if cls == "F":
            if rt not in seen:
                seen.add(rt)
                entries.append({"word": rt, "root": rt, "suffix": "", "kind": "function",
                                "ph_ids": word_to_25_ids(rt_ipa), "kata": rt_kata})
    for p in PARTICLES:
        if p not in seen:
            seen.add(p)
            entries.append({"word": p, "root": "", "suffix": p, "kind": "particle",
                            "ph_ids": word_to_25_ids(PARTICLE_IPA[p]), "kata": PARTICLE_KATA[p]})
    for ij in INTERJECTIONS:
        if ij not in seen:
            seen.add(ij)
            entries.append({"word": ij, "root": ij, "suffix": "", "kind": "interjection",
                            "ph_ids": word_to_25_ids(INTERJ_IPA[ij]), "kata": INTERJ_KATA[ij]})
    w2i = {e["word"]: i for i, e in enumerate(entries)}
    mat, lens = decoder.build_lexicon_arrays([e["ph_ids"] for e in entries])
    return entries, w2i, mat, lens

LEX_BASE = build_decoder_lexicon("shoheme", "ʃoheme", "ショヘメ")
LEX_N1 = build_decoder_lexicon(N1_CAND["word"], N1_CAND["ipa_plain"], N1_CAND["kata"])
LEX_N2 = build_decoder_lexicon(N2_CAND["word"], N2_CAND["ipa_plain"], N2_CAND["kata"])
LEX_BY_VAR = {"P0": LEX_BASE, "P1": LEX_BASE, "P2": LEX_BASE, "N1": LEX_N1, "N2": LEX_N2}
NOT_WORD_BY_VAR = {"P0": "shoheme", "P1": "shoheme", "P2": "shoheme", "N1": N1_CAND["word"], "N2": N2_CAND["word"]}

# Exact 13 T8_negation doubled sentences from the battery stratified sample
T8_IDS = [291, 294, 296, 302, 303, 306, 313, 314, 315, 323, 325, 327, 329]
by_id = {r["id"]: r for r in all_corpus}
neg_13 = [dict(by_id[i]) for i in T8_IDS]

# 20 non-negated sentences stratified from T1, T2, T3, T4, T6, T7 (seed=42)
NON_NEG_TMPLS = ["T1_statement", "T2_location", "T3_recipient", "T4_question", "T6_request", "T7_conflict"]
rng = np.random.default_rng(42)
pool_by_t = {t: sorted([r for r in all_corpus if r["template"] == t], key=lambda x: x["id"]) for t in NON_NEG_TMPLS}
tot_pool = sum(len(v) for v in pool_by_t.values())
alloc = {t: max(1, int(round(len(v) * 20 / tot_pool))) for t, v in pool_by_t.items()}
while sum(alloc.values()) > 20:
    alloc[max(alloc, key=lambda k: alloc[k])] -= 1
while sum(alloc.values()) < 20:
    alloc[max(pool_by_t, key=lambda k: len(pool_by_t[k]) - alloc[k])] += 1

non_neg_20 = []
for t in NON_NEG_TMPLS:
    idxs = sorted(rng.choice(len(pool_by_t[t]), size=alloc[t], replace=False))
    for i in idxs:
        non_neg_20.append(dict(pool_by_t[t][i]))

BASE_33 = neg_13 + non_neg_20
USED_IDS = {r["id"] for r in BASE_33}
print(f"BASE_33: {len(neg_13)} T8_negation + {len(non_neg_20)} non-negated = {len(BASE_33)} sentences")

# Transform sentences per variant
def make_variant_items(base_sents):
    items = []
    for r in base_sents:
        is_neg = (r["template"] == "T8_negation")
        # P0: baseline
        items.append({"variant": "P0", "id": r["id"], "template": r["template"], "is_neg": int(is_neg),
                      "spelling": r["spelling"], "phonemes": r["phonemes"], "not_word": "shoheme"})
        # P1: stressed particle (stress mark before the particle vowel)
        ph_toks = r["phonemes"].split()
        last = ph_toks[-1]
        punct = "." if last.endswith(".") else ""
        bare = last.rstrip(".")
        assert bare in PARTICLE_STRESSED, f"Unexpected final particle IPA: {bare} in {r}"
        p1_ph = " ".join(ph_toks[:-1] + [PARTICLE_STRESSED[bare] + punct])
        items.append({"variant": "P1", "id": r["id"], "template": r["template"], "is_neg": int(is_neg),
                      "spelling": r["spelling"], "phonemes": p1_ph, "not_word": "shoheme"})
        # P2: comma before the particle
        sp_toks = r["spelling"].split()
        p2_sp = " ".join(sp_toks[:-2] + [sp_toks[-2] + ",", sp_toks[-1]])
        p2_ph = " ".join(ph_toks[:-2] + [ph_toks[-2] + ",", ph_toks[-1]])
        items.append({"variant": "P2", "id": r["id"], "template": r["template"], "is_neg": int(is_neg),
                      "spelling": p2_sp, "phonemes": p2_ph, "not_word": "shoheme"})
        # N1 & N2: negation sentences only (baseline P0 particle)
        if is_neg:
            for vname, cand in [("N1", N1_CAND), ("N2", N2_CAND)]:
                n_sp = re.sub(r"\bshoheme\b", cand["word"], r["spelling"])
                n_ph = r["phonemes"].replace("ʃohˈeme", cand["ipa"])
                items.append({"variant": vname, "id": r["id"], "template": r["template"], "is_neg": 1,
                              "spelling": n_sp, "phonemes": n_ph, "not_word": cand["word"]})
    return items

# Disjoint hyphenated style prompt pool (12 unused sentences, incl. 3 T8 sentences so `not` style is shown)
unused_non_neg = [r for r in all_corpus if r["id"] not in USED_IDS and r["template"] in NON_NEG_TMPLS][:9]
unused_t8 = [r for r in all_corpus if r["id"] not in USED_IDS and r["template"] == "T8_negation"][:3]
STYLE_POOL = unused_non_neg + unused_t8

def build_hyphenated_prompt(variant: str, rx: str) -> str:
    entries, w2i, _, _ = LEX_BY_VAR[variant]
    not_w = NOT_WORD_BY_VAR[variant]
    is_ja = (rx == "ja")
    out_sents = []
    for r in STYLE_POOL:
        sp = re.sub(r"\bshoheme\b", not_w, r["spelling"]) if variant in ("N1", "N2") else r["spelling"]
        toks = tokenize_spelling(sp)
        fmt = []
        for w in toks:
            e = entries[w2i[w]]
            if e["suffix"] and e["root"]:
                if is_ja:
                    rt_k = ROOT_KATA.get(e["root"], e["root"])
                    fmt.append(f"{rt_k}-{SUFFIX_KATA[e['suffix']]}")
                else:
                    fmt.append(f"{e['root']}-{e['suffix']}")
            else:
                fmt.append(e["kata"] if is_ja else w)
        if variant == "P2" and len(fmt) >= 2:
            fmt[-2] = fmt[-2] + ("、" if is_ja else ",")
        out_sents.append(" ".join(fmt) + ("。" if is_ja else "."))
    return " ".join(out_sents)

SENDERS = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "if_sara", "jf_alpha"]
RECEIVERS = ["en", "es", "fr", "it", "ja", "zh"]
VARIANTS = ["P0", "P1", "P2", "N1", "N2"]

if SMOKE_TEST:
    RUN_BASE = [neg_13[0], neg_13[1], non_neg_20[0]]
    RUN_SENDERS = ["af_heart"]
    RUN_RECEIVERS = ["en"]
else:
    RUN_BASE = BASE_33
    RUN_SENDERS = SENDERS
    RUN_RECEIVERS = RECEIVERS

ITEMS = make_variant_items(RUN_BASE)
print(f"Total variant utterances: {len(ITEMS)} x {len(RUN_SENDERS)} senders = {len(ITEMS)*len(RUN_SENDERS)} clips")


# %% cell 3
# Cell 3: Render All Clips with Kokoro (6 Senders) + room_10db Degradation + Durations
import torch
from huggingface_hub import hf_hub_download
from kokoro.model import KModel

t0 = time.time()
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
kmodel = KModel().to(DEVICE).eval()
voices = {}
for v in RUN_SENDERS:
    vp = hf_hub_download(repo_id="hexgrad/Kokoro-82M", filename=f"voices/{v}.pt")
    voices[v] = torch.load(vp, weights_only=True).to(DEVICE)

AUDIO_CACHE = {}   # (variant, id, sender) -> noisy16
DUR_CACHE = {}     # (variant, id, sender) -> dur_s

for si, s_name in enumerate(RUN_SENDERS):
    for it in ITEMS:
        ps = it["phonemes"]
        torch.manual_seed(2000 + it["id"] * 10 + si)
        pack = voices[s_name]
        ref_s = pack[min(max(len(ps) - 1, 0), len(pack) - 1)]
        with torch.no_grad():
            out = kmodel(ps, ref_s, speed=1.0, return_output=True)
        wav24 = out.audio.detach().cpu().numpy().astype(np.float32).squeeze()
        dur_s = len(wav24) / audio_channel.SR_KOKORO
        wav16 = audio_channel.resample_to_16k(wav24)
        # Same clip_key seed per (id, sender) across variants for paired noise control!
        noisy16 = audio_channel.apply_channel(wav16, "room_10db", clip_key=f"S{it['id']:03d}:{s_name}")
        key = (it["variant"], it["id"], s_name)
        AUDIO_CACHE[key] = noisy16
        DUR_CACHE[key] = round(dur_s, 4)

print(f"Rendered {len(AUDIO_CACHE)} clips in {time.time()-t0:.1f}s.")
del kmodel, voices
gc.collect()
if torch.cuda.is_available():
    torch.cuda.empty_cache()


# %% cell 4
# Cell 4: Whisper large-v3-turbo (Hyphenated Disjoint Style Prompt) + E1 Viterbi (Checkpointed per variant x rx)
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
from phonemizer import phonemize

t_w0 = time.time()
WHISPER_ID = "openai/whisper-large-v3-turbo"
w_proc = AutoProcessor.from_pretrained(WHISPER_ID)
w_model = AutoModelForSpeechSeq2Seq.from_pretrained(
    WHISPER_ID,
    torch_dtype=torch.float16 if DEVICE == "cuda" else torch.float32,
    low_cpu_mem_usage=True,
).to(DEVICE).eval()

def batch_transcribe_safe(audios, lang, prompt_str, batch_size=16, max_prompt_toks=224):
    p_ids = w_proc.get_prompt_ids(prompt_str, return_tensors="pt")
    if p_ids.shape[-1] > max_prompt_toks:
        p_ids = p_ids[:max_prompt_toks]
    p_ids = p_ids.to(DEVICE)
    out = []
    for b0 in range(0, len(audios), batch_size):
        feats = w_proc(audios[b0:b0+batch_size], sampling_rate=16000, return_tensors="pt").input_features.to(
            DEVICE, dtype=w_model.dtype
        )
        with torch.no_grad():
            gen = w_model.generate(feats, language=lang, task="transcribe", prompt_ids=p_ids, max_new_tokens=96, do_sample=False)
        out.extend([t.strip() for t in w_proc.batch_decode(gen, skip_special_tokens=True)])
    return out

def batch_transcript_to_25(texts, lang):
    espeak_lang = g2p_mapper.ESPEAK_LANG_MAP[lang]
    cleaned, empty_mask = [], []
    for t in texts:
        s = (t or "").strip()
        if lang == "ja" and s:
            s = g2p_mapper._ja_to_kana(s)
        if not s:
            cleaned.append("a"); empty_mask.append(True)
        else:
            cleaned.append(s); empty_mask.append(False)
    try:
        ipas = phonemize(cleaned, language=espeak_lang, backend="espeak", strip=True, preserve_punctuation=False, with_stress=False, njobs=2)
        if isinstance(ipas, str): ipas = [ipas]
    except Exception:
        ipas = [g2p_mapper.transcript_to_ipa(t, lang) for t in texts]
    out = []
    for ipa, is_empty in zip(ipas, empty_mask):
        out.append([] if is_empty else [g2p_mapper.PHONEME_TO_ID[p] for p in g2p_mapper.ipa_to_25(ipa) if p in g2p_mapper.PHONEME_TO_ID])
    return out

# Warm up Numba Viterbi
_s0 = np.array(E1_COSTS["en"]["sub_cost"], dtype=np.float32)
_d0 = np.array(E1_COSTS["en"]["del_cost"], dtype=np.float32)
_i0 = np.array(E1_COSTS["en"]["ins_cost"], dtype=np.float32)
_ = decoder.viterbi_segment_stream(np.array([0, 20, 1, 20], dtype=np.int32), LEX_BASE[2], LEX_BASE[3], _s0, _d0, _i0)

prefix = "smoke_" if SMOKE_TEST else ""
frames = []
for vname in VARIANTS:
    v_items = [it for it in ITEMS if it["variant"] == vname]
    entries, w2i, lmat, llens = LEX_BY_VAR[vname]
    meta = [(it, s) for s in RUN_SENDERS for it in v_items]
    audios = [AUDIO_CACHE[(it["variant"], it["id"], s)] for it, s in meta]
    for rx in RUN_RECEIVERS:
        ckpt = CKPT_DIR / f"{prefix}confirm_{vname}_{rx}.csv"
        if ckpt.exists():
            df_b = pd.read_csv(ckpt)
            if len(df_b) == len(meta):
                print(f"[resume] {ckpt.name} ({len(df_b)} rows)")
                frames.append(df_b)
                continue
        tb = time.time()
        prompt_str = build_hyphenated_prompt(vname, rx)
        texts = batch_transcribe_safe(audios, rx, prompt_str, batch_size=16)
        ph_seqs = batch_transcript_to_25(texts, rx)
        sub_c = np.array(E1_COSTS[rx]["sub_cost"], dtype=np.float32)
        del_c = np.array(E1_COSTS[rx]["del_cost"], dtype=np.float32)
        ins_c = np.array(E1_COSTS[rx]["ins_cost"], dtype=np.float32)

        rows = []
        for (it, s_name), txt, ph_ids in zip(meta, texts, ph_seqs):
            hyp_ids = decoder.viterbi_segment_stream(np.array(ph_ids, dtype=np.int32), lmat, llens, sub_c, del_c, ins_c, word_penalty=0.25, max_len_slack=3)
            hyp_w = [entries[int(i)]["word"] for i in hyp_ids]
            ref_w = tokenize_spelling(it["spelling"])
            al = decoder.align_sequences(ref_w, hyp_w)
            word_acc = max(0.0, 1.0 - (al["subs"] + al["dels"] + al["ins"]) / max(len(ref_w), 1))
            exact_sent = 1.0 if ref_w == hyp_w else 0.0
            ref_part = ref_w[-1]
            particle_acc = 1.0 if (len(hyp_w) > 0 and hyp_w[-1] == ref_part) else 0.0
            not_w = it["not_word"]
            if it["is_neg"]:
                not_heard_any = 1.0 if not_w in hyp_w else 0.0
                not_ref_cnt = sum(1 for rw, hw in al["pairs"] if rw == not_w)
                not_hit_cnt = sum(1 for rw, hw in al["pairs"] if rw == not_w and hw == not_w)
                not_per_tok = not_hit_cnt / max(not_ref_cnt, 1)
            else:
                not_heard_any = np.nan
                not_per_tok = np.nan
            rows.append({
                "variant": vname, "id": it["id"], "template": it["template"], "is_neg": it["is_neg"],
                "sender": s_name, "rx": rx, "dur_s": DUR_CACHE[(vname, it["id"], s_name)],
                "word_acc": word_acc, "exact_sent": exact_sent, "particle_acc": particle_acc,
                "not_heard_any": not_heard_any, "not_per_tok": not_per_tok,
                "ref_words": " ".join(ref_w), "hyp_words": " ".join(hyp_w), "whisper_text": txt,
            })
        df_b = pd.DataFrame(rows)
        df_b.to_csv(ckpt, index=False)
        frames.append(df_b)
        print(f"[done+ckpt] {vname} rx={rx} ({len(df_b)} trials in {time.time()-tb:.1f}s)")

df_all = pd.concat(frames, ignore_index=True)
df_all.to_csv(CKPT_DIR / f"{prefix}confirm_trials.csv", index=False)
print(f"All decoding done: {len(df_all)} rows in {time.time()-t_w0:.1f}s.")


# %% cell 5
# Cell 5: Paired Cluster Bootstrap by Sentence, Pre-Registered Decision Rules, Summary (<=20 lines), Zip
import requests

def paired_cluster_boot(df_v, df_base, col, n_boot=2000, seed=42):
    """Cluster bootstrap by sentence ID on paired sentence means (variant - P0)."""
    sv = df_v.groupby("id")[col].mean().dropna()
    sb = df_base.groupby("id")[col].mean().dropna()
    common = sorted(set(sv.index) & set(sb.index))
    if not common:
        return np.nan, np.nan, np.nan, np.nan, np.nan
    va = np.array([sv[i] for i in common], dtype=np.float64)
    ba = np.array([sb[i] for i in common], dtype=np.float64)
    diff = va - ba
    m_v = float(np.mean(va))
    m_d = float(np.mean(diff))
    if len(common) < 2:
        return m_v, m_d, m_d, m_d, float(np.mean(ba))
    rng_b = np.random.default_rng(seed)
    idx = rng_b.integers(0, len(common), size=(n_boot, len(common)))
    bd = np.mean(diff[idx], axis=1)
    lo, hi = np.percentile(bd, [2.5, 97.5])
    return m_v, m_d, float(lo), float(hi), float(np.mean(ba))

subsets = [
    ("all6", df_all),
    ("non_ja5", df_all[df_all["rx"] != "ja"]),
    ("ja_only", df_all[df_all["rx"] == "ja"]),
]

res_rows = []
for sname, sdf in subsets:
    if len(sdf) == 0:
        continue
    df_p0 = sdf[sdf["variant"] == "P0"]
    for vname in VARIANTS:
        df_v = sdf[sdf["variant"] == vname]
        if len(df_v) == 0:
            continue
        is_neg_only = vname in ("N1", "N2")
        base_cmp = df_p0[df_p0["is_neg"] == 1] if is_neg_only else df_p0
        rec = {"subset": sname, "variant": vname, "n_trials": len(df_v), "n_sents": df_v["id"].nunique()}
        for col in ["particle_acc", "not_heard_any", "not_per_tok", "word_acc", "exact_sent", "dur_s"]:
            mv, md, lo, hi, mb = paired_cluster_boot(df_v, base_cmp, col, n_boot=500 if SMOKE_TEST else 2000)
            rec[col] = round(mv, 4) if not np.isnan(mv) else np.nan
            rec[f"{col}_diff"] = round(md, 4) if not np.isnan(md) else np.nan
            rec[f"{col}_ci_lo"] = round(lo, 4) if not np.isnan(lo) else np.nan
            rec[f"{col}_ci_hi"] = round(hi, 4) if not np.isnan(hi) else np.nan
        res_rows.append(rec)

df_res = pd.DataFrame(res_rows)
df_res.to_csv(CKPT_DIR / f"{prefix}confirm_paired_bootstrap.csv", index=False)

# Pre-registered decision logic (evaluated on all6)
a6 = df_res[df_res["subset"] == "all6"].set_index("variant")
p1_ok = (a6.loc["P1", "particle_acc_ci_lo"] > 0) and (a6.loc["P1", "word_acc_diff"] >= -0.02)
p2_vs_p1 = a6.loc["P2", "particle_acc"] - a6.loc["P1", "particle_acc"]
p2_ok = (a6.loc["P2", "particle_acc_ci_lo"] > 0) and (p2_vs_p1 >= 0.05)
if p2_ok:
    part_decision = f"ADOPT P2 (comma; +{a6.loc['P2','particle_acc_diff']*100:.1f} pts vs P0, +{p2_vs_p1*100:.1f} vs P1)"
elif p1_ok:
    part_decision = f"ADOPT P1 (stress; +{a6.loc['P1','particle_acc_diff']*100:.1f} pts vs P0)"
else:
    part_decision = "KEEP P0 (neither P1 nor P2 cleared rule)"

n1_ok = a6.loc["N1", "not_heard_any_ci_lo"] > 0
n2_ok = a6.loc["N2", "not_heard_any_ci_lo"] > 0
if n1_ok and n2_ok:
    best_n = "N1" if a6.loc["N1", "not_heard_any"] >= a6.loc["N2", "not_heard_any"] else "N2"
    not_decision = f"ADOPT {best_n} ({NOT_WORD_BY_VAR[best_n]}; +{a6.loc[best_n,'not_heard_any_diff']*100:.1f} pts)"
elif n1_ok:
    not_decision = f"ADOPT N1 ({N1_CAND['word']}; +{a6.loc['N1','not_heard_any_diff']*100:.1f} pts)"
elif n2_ok:
    not_decision = f"ADOPT N2 ({N2_CAND['word']}; +{a6.loc['N2','not_heard_any_diff']*100:.1f} pts)"
else:
    not_decision = "KEEP shoheme (neither N1 nor N2 cleared CI>0)"

# Build confirm_summary.md (STRICT <= 20 lines)
lines = [
    "# Confirmation Run Summary (room_10db, hyphenated prompt)",
    f"Candidates: N1=`{N1_CAND['word']}` (min E1 3.844), N2=`{N2_CAND['word']}` (min E1 3.789).",
    f"**Particle decision:** {part_decision}",
    f"**Negation decision:** {not_decision}",
    "",
    "## All-6 Receivers (paired diff vs P0, cluster bootstrap by sentence)",
    "| Var | Part | dPart [95% CI] | NotAny | dNotAny [95% CI] | NotTok | Word | Exact | dSec |",
    "|---|---:|---|---:|---|---:|---:|---:|---:|",
]
for v in VARIANTS:
    r = a6.loc[v]
    na = f"{r['not_heard_any']:.3f}" if pd.notna(r["not_heard_any"]) else "-"
    dna = f"{r['not_heard_any_diff']:+.3f} [{r['not_heard_any_ci_lo']:+.3f},{r['not_heard_any_ci_hi']:+.3f}]" if pd.notna(r["not_heard_any_diff"]) else "-"
    nt = f"{r['not_per_tok']:.3f}" if pd.notna(r["not_per_tok"]) else "-"
    lines.append(
        f"| {v} | {r['particle_acc']:.3f} | {r['particle_acc_diff']:+.3f} [{r['particle_acc_ci_lo']:+.3f},{r['particle_acc_ci_hi']:+.3f}] | "
        f"{na} | {dna} | {nt} | {r['word_acc']:.3f} | {r['exact_sent']:.3f} | {r['dur_s_diff']:+.2f}s |"
    )

ja_sub = df_res[df_res["subset"] == "ja_only"]
if len(ja_sub) > 0:
    lines.append("")
    lines.append("## ja Receiver (outlier reported separately)")
    ja_parts = [f"{r['variant']}: part={r['particle_acc']:.3f}, notAny={r['not_heard_any']:.3f}, word={r['word_acc']:.3f}"
                for _, r in ja_sub.iterrows()]
    lines.append(" | ".join(ja_parts[:3]))
    lines.append(" | ".join(ja_parts[3:]))

lines = lines[:20]
sum_path = CKPT_DIR / f"{prefix}confirm_summary.md"
sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

zip_path = DRIVE_ROOT / (f"smoke_{RESULTS_ZIP_NAME}" if SMOKE_TEST else RESULTS_ZIP_NAME)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(CKPT_DIR.glob(f"{prefix}*")):
        if p.is_file() and p.suffix in (".csv", ".md"):
            zf.write(p, arcname=p.name)
print(f"\nZipped -> {zip_path} ({zip_path.stat().st_size:,} bytes)")


