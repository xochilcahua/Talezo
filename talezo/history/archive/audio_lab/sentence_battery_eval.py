# %% cell 0
# # Conlang Validation Battery (`conlang_battery_eval.ipynb`)
# **One-click Colab Run-All** (`Runtime -> Run all`, T4/L4/A100 GPU).
# - Reuses `audition_lab` (`audio_channel.py`, `decoder.py`, `g2p_mapper.py`, `rhythm_metrics.py`, `e1_confusion_costs.json`) embedded directly in Cell 1 (no manual uploads required).
# - Checkpoints every block (~3-10 min) to `/content/drive/MyDrive/conlang_battery_ckpt/` and resumes cleanly if re-run.
# - Outputs `/content/drive/MyDrive/conlang_battery_results.zip`.

# %% cell 1
# Cell 1: Configuration, Drive Mount, Dependencies, and Embedded Workspace Pack
import os, sys, io, time, json, math, base64, tarfile, zipfile, gc, subprocess
from pathlib import Path

# === CONFIG ===
SMOKE_TEST = False          # Set True for <3 min smoke test (3 sentences x 1 sender x 1 receiver)
CKPT_DIR_NAME = "conlang_battery_ckpt"
RESULTS_ZIP_NAME = "conlang_battery_results.zip"
LLM_MODEL_ID = "Qwen/Qwen3-4B"
LLM_FALLBACK_ID = "Qwen/Qwen2.5-3B-Instruct"

# Mount Google Drive (graceful fallback if outside Colab)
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
WORK_DIR = Path("/content/battery_work")
WORK_DIR.mkdir(parents=True, exist_ok=True)
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

# Install dependencies if missing (fast no-op if already installed)
def ensure_pkgs():
    pkgs = [
        ("kokoro", "kokoro==0.7.16"),
        ("phonemizer", "phonemizer"),
        ("espeakng_loader", "espeakng-loader"),
        ("pykakasi", "pykakasi"),
        ("numba", "numba"),
        ("transformers", "transformers>=4.49.0"),
        ("accelerate", "accelerate"),
        ("bitsandbytes", "bitsandbytes"),
        ("requests", "requests"),
    ]
    missing = []
    for mod, spec in pkgs:
        try:
            __import__(mod)
        except ImportError:
            missing.append(spec)
    if missing:
        print("Installing:", missing)
        k_specs = [m for m in missing if m.startswith("kokoro")]
        o_specs = [m for m in missing if not m.startswith("kokoro")]
        if o_specs:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + o_specs)
        if k_specs:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "munch", "loguru"])
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--ignore-requires-python", "--no-deps"] + k_specs)
    import importlib.util
    spec = importlib.util.find_spec("kokoro")
    if spec and spec.origin:
        ki = Path(spec.origin)
        kt = ki.read_text()
        if "from .pipeline import KPipeline" in kt:
            ki.write_text(kt.replace("from .pipeline import KPipeline", "# from .pipeline import KPipeline"))

ensure_pkgs()

# Extract embedded workspace files (exact audition_lab modules + battery inputs)
# The embedded input pack was removed for the archive. Copy the files named in README.md into WORK_DIR.
print("Ready. WORK_DIR:", sorted(os.listdir(WORK_DIR)))
print("CKPT_DIR:", CKPT_DIR, "| SMOKE_TEST:", SMOKE_TEST)


# %% cell 2
# Cell 2: Stratified Sample (144 + 20 T8 Single-Negation), Full Decoder Lexicon, Katakana & Prompts
import re, collections
import numpy as np
import pandas as pd

import audio_channel
import decoder
import g2p_mapper
import rhythm_metrics

# Load inputs
all_corpus = [json.loads(l) for l in open(WORK_DIR / "corpus_battery.jsonl", encoding="utf-8")]
df_seed = pd.read_csv(WORK_DIR / "lexicon_seed.csv")
df_lex500 = pd.read_csv(WORK_DIR / "lexicon_500.csv")
E1_COSTS = json.load(open(WORK_DIR / "e1_confusion_costs.json", encoding="utf-8"))

# Root -> Katakana lookup from lexicon_500.csv
ROOT_KATA = dict(zip(df_lex500["spelling"], df_lex500["katakana"]))
SUFFIX_KATA = {
    "ga": "ガ", "pa": "パ", "ni": "ニ", "de": "デ",
    "ko": "コ", "ro": "ロ", "ki": "キ", "no": "ノ", "ri": "リ",
}
PARTICLE_KATA = {"ka": "カ", "da": "ダ", "ma": "マ", "ya": "ヤ", "shi": "シ", "wa": "ワ"}
INTERJ_KATA = {"dariko": "ダリコ", "nomaki": "ノマキ", "pakino": "パキノ", "shinopa": "シノパ"}

ROLE_SUFFIXES = ["ga", "pa", "ni", "de"]
SOURCE_SUFFIXES = ["ko", "ro", "ki", "no", "ri"]
PARTICLES = ["ka", "da", "ma", "ya", "shi", "wa"]
INTERJECTIONS = ["dariko", "nomaki", "pakino", "shinopa"]
INTERJ_IPA = {"dariko": "dariko", "nomaki": "nomaki", "pakino": "pakino", "shinopa": "ʃinopa"}
SUFFIX_IPA = {"ga": "ɡa", "pa": "pa", "ni": "ni", "de": "de", "ko": "ko", "ro": "ro", "ki": "ki", "no": "no", "ri": "ri"}
PARTICLE_IPA = {"ka": "ka", "da": "da", "ma": "ma", "ya": "ja", "shi": "ʃi", "wa": "wa"}

def strip_stress(ipa_s: str) -> str:
    return ipa_s.replace("ˈ", "").replace("ˌ", "")

def word_to_25_ids(ipa_s: str) -> list[int]:
    return [g2p_mapper.PHONEME_TO_ID[p] for p in g2p_mapper.ipa_to_25(ipa_s)]

# Build full decoder lexicon per BATTERY_TASK.md step 4
lex_entries = []  # list of dicts: {word, root, suffix, kind, ipa, ph_ids, kata}
seen_words = set()

for _, row in df_seed.iterrows():
    rt = str(row["spelling"]).strip()
    cls = str(row["class"]).strip()
    rt_ipa = strip_stress(str(row["ipa_stressed"]).strip())
    rt_kata = ROOT_KATA.get(rt, rt)
    if cls in ("N", "M", "NV"):
        for suf in ROLE_SUFFIXES:
            w = rt + suf
            if w not in seen_words:
                seen_words.add(w)
                w_ipa = rt_ipa + SUFFIX_IPA[suf]
                lex_entries.append({
                    "word": w, "root": rt, "suffix": suf, "kind": "noun_role",
                    "ipa": w_ipa, "ph_ids": word_to_25_ids(w_ipa), "kata": rt_kata + SUFFIX_KATA[suf],
                })
    if cls in ("V", "NV"):
        for suf in SOURCE_SUFFIXES:
            w = rt + suf
            if w not in seen_words:
                seen_words.add(w)
                w_ipa = rt_ipa + SUFFIX_IPA[suf]
                lex_entries.append({
                    "word": w, "root": rt, "suffix": suf, "kind": "verb_source",
                    "ipa": w_ipa, "ph_ids": word_to_25_ids(w_ipa), "kata": rt_kata + SUFFIX_KATA[suf],
                })
    if cls == "F":
        w = rt
        if w not in seen_words:
            seen_words.add(w)
            lex_entries.append({
                "word": w, "root": rt, "suffix": "", "kind": "function",
                "ipa": rt_ipa, "ph_ids": word_to_25_ids(rt_ipa), "kata": rt_kata,
            })

for p in PARTICLES:
    if p not in seen_words:
        seen_words.add(p)
        lex_entries.append({
            "word": p, "root": "", "suffix": p, "kind": "particle",
            "ipa": PARTICLE_IPA[p], "ph_ids": word_to_25_ids(PARTICLE_IPA[p]), "kata": PARTICLE_KATA[p],
        })

for ij in INTERJECTIONS:
    if ij not in seen_words:
        seen_words.add(ij)
        lex_entries.append({
            "word": ij, "root": ij, "suffix": "", "kind": "interjection",
            "ipa": INTERJ_IPA[ij], "ph_ids": word_to_25_ids(INTERJ_IPA[ij]), "kata": INTERJ_KATA[ij],
        })

WORD2IDX = {e["word"]: i for i, e in enumerate(lex_entries)}
IDX2ENTRY = lex_entries
LEX_MAT, LEX_LENS = decoder.build_lexicon_arrays([e["ph_ids"] for e in lex_entries])
print(f"Decoder lexicon size: {len(lex_entries)} entries (max_ph_len={LEX_MAT.shape[1]})")

def tokenize_spelling(s: str) -> list[str]:
    return [tok for tok in re.sub(r"[.,;!?]", " ", s).split() if tok]

# Verify 100% coverage of corpus_battery.jsonl
oov = set()
for r in all_corpus:
    for tok in tokenize_spelling(r["spelling"]):
        if tok not in WORD2IDX:
            oov.add(tok)
assert not oov, f"OOV words in corpus: {oov}"
print("Corpus OOV check: 0 OOV words (100% covered).")

# Stratified sample of 144 sentences by "template" (deterministic seed=42)
rng = np.random.default_rng(42)
by_tmpl = collections.defaultdict(list)
for r in all_corpus:
    by_tmpl[r["template"]].append(r)

total_n = len(all_corpus)
target_n = 144
raw_alloc = {t: max(1, int(round(len(items) * target_n / total_n))) for t, items in by_tmpl.items()}
# Adjust to hit exact 144
while sum(raw_alloc.values()) > target_n:
    t_max = max(raw_alloc, key=lambda k: raw_alloc[k])
    raw_alloc[t_max] -= 1
while sum(raw_alloc.values()) < target_n:
    t_max = max(by_tmpl, key=lambda k: len(by_tmpl[k]) - raw_alloc[k])
    raw_alloc[t_max] += 1

sampled_144 = []
sampled_ids = set()
for t in sorted(by_tmpl):
    items = sorted(by_tmpl[t], key=lambda x: x["id"])
    idxs = rng.choice(len(items), size=raw_alloc[t], replace=False)
    for i in sorted(idxs):
        rec = dict(items[i])
        rec["sent_key"] = f"S{rec['id']:03d}"
        rec["neg_variant"] = "doubled" if rec["template"] == "T8_negation" else "none"
        sampled_144.append(rec)
        sampled_ids.add(rec["id"])

# Plus 20 T8_negation sentences rewritten with a single "not" (drop post-verbal shoheme)
t8_all = sorted(by_tmpl["T8_negation"], key=lambda x: x["id"])
t8_in_144 = [r for r in t8_all if r["id"] in sampled_ids]
t8_extra = [r for r in t8_all if r["id"] not in sampled_ids]
t8_for_single = (t8_in_144 + t8_extra)[:20]

def make_single_neg(r: dict) -> dict:
    # Remove the SECOND occurrence of shoheme (post-verbal NOT) in spelling, phonemes, and gloss
    sp_toks = r["spelling"].split()
    ph_toks = r["phonemes"].split()
    gl_toks = r["gloss"].split()
    neg_sp_idxs = [i for i, t in enumerate(sp_toks) if t.rstrip(".,;") == "shoheme"]
    neg_gl_idxs = [i for i, t in enumerate(gl_toks) if t == "NOT"]
    assert len(neg_sp_idxs) >= 2 and len(neg_gl_idxs) >= 2, f"Unexpected T8 format: {r}"
    drop_i = neg_sp_idxs[1]
    drop_g = neg_gl_idxs[1]
    new_sp = " ".join(sp_toks[:drop_i] + sp_toks[drop_i+1:])
    new_ph = " ".join(ph_toks[:drop_i] + ph_toks[drop_i+1:])
    new_gl = " ".join(gl_toks[:drop_g] + gl_toks[drop_g+1:])
    out = dict(r)
    out["sent_key"] = f"S{r['id']:03d}_neg1"
    out["template"] = "T8_negation_single"
    out["neg_variant"] = "single"
    out["spelling"] = new_sp
    out["phonemes"] = new_ph
    out["gloss"] = new_gl
    out["n_words"] = len(tokenize_spelling(new_sp))
    out["n_syll"] = max(1, r["n_syll"] - 3)
    return out

single_neg_20 = [make_single_neg(r) for r in t8_for_single]
BATTERY = sampled_144 + single_neg_20
print(f"BATTERY total: {len(BATTERY)} sentences ({len(sampled_144)} stratified + {len(single_neg_20)} T8 single-neg)")

# Disjoint style pool (unused corpus sentences) for prompts (a) and (b)
style_pool = [r for r in all_corpus if r["id"] not in sampled_ids][:18]

def format_sentence_for_prompt(spelling: str, mode: str, rx: str) -> str:
    is_ja = (rx == "ja")
    # Preserve punctuation roughly
    toks = tokenize_spelling(spelling)
    out = []
    for w in toks:
        e = IDX2ENTRY[WORD2IDX[w]]
        if mode == "hyphenated" and e["suffix"] and e["root"]:
            if is_ja:
                rt_k = ROOT_KATA.get(e["root"], e["root"])
                out.append(f"{rt_k}-{SUFFIX_KATA[e['suffix']]}")
            else:
                out.append(f"{e['root']}-{e['suffix']}")
        else:
            out.append(e["kata"] if is_ja else w)
    sep = " " if not is_ja else " "
    end = "。" if is_ja else "."
    return sep.join(out) + end

STYLE_PROMPTS = {}
for mode in ("joined", "hyphenated"):
    for rx in ("en", "es", "fr", "it", "ja", "zh"):
        parts = [format_sentence_for_prompt(r["spelling"], mode, rx) for r in style_pool[:12]]
        STYLE_PROMPTS[(mode, rx)] = " ".join(parts)

def get_prompt(sent_rec: dict, mode: str, rx: str) -> str:
    if mode in ("joined", "hyphenated"):
        return STYLE_PROMPTS[(mode, rx)]
    return format_sentence_for_prompt(sent_rec["spelling"], "joined", rx)

SENDERS = ["af_heart", "am_michael", "ef_dora", "ff_siwis", "if_sara", "jf_alpha"]
RECEIVERS = ["en", "es", "fr", "it", "ja", "zh"]
PROMPT_MODES = ["joined", "hyphenated", "context_primed"]

if SMOKE_TEST:
    # 3 sentences (1 statement, 1 T8 doubled, 1 T8 single) x 1 sender x 1 receiver
    t1 = next(r for r in BATTERY if r["template"] == "T1_statement")
    t8d = next(r for r in BATTERY if r["template"] == "T8_negation")
    t8s = next(r for r in BATTERY if r["template"] == "T8_negation_single")
    RUN_BATTERY = [t1, t8d, t8s]
    RUN_SENDERS = ["af_heart"]
    RUN_RECEIVERS = ["en"]
    print("SMOKE_TEST active: 3 sentences x 1 sender x 1 receiver x 3 prompt modes.")
else:
    RUN_BATTERY = BATTERY
    RUN_SENDERS = SENDERS
    RUN_RECEIVERS = RECEIVERS


# %% cell 3
# Cell 3: Kokoro Rendering (6 Senders), Rhythm Metrics, and room_10db Degradation (Checkpointed)
import torch
from huggingface_hub import hf_hub_download
from kokoro.model import KModel

t_start = time.time()
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print("Using device:", DEVICE)

kmodel = KModel().to(DEVICE).eval()
voices = {}
for v in RUN_SENDERS:
    vp = hf_hub_download(repo_id="hexgrad/Kokoro-82M", filename=f"voices/{v}.pt")
    voices[v] = torch.load(vp, weights_only=True).to(DEVICE)

# Cache rendered degraded 16k audio locally (fast RAM/local disk) & checkpoint rhythm CSV to Drive
AUDIO_CACHE = {}   # (sent_key, sender) -> noisy_16k float32
rhythm_ckpt = CKPT_DIR / ("rhythm_smoke.csv" if SMOKE_TEST else "rhythm_metrics.csv")
rhythm_rows = []
done_rhythm = set()
if rhythm_ckpt.exists():
    df_prev_r = pd.read_csv(rhythm_ckpt)
    rhythm_rows = df_prev_r.to_dict("records")
    done_rhythm = {(r["sent_key"], r["sender"]) for r in rhythm_rows}
    print(f"Resuming rhythm metrics: {len(done_rhythm)} already checkpointed.")

def render_kokoro_clip(ps: str, voice_name: str, seed: int = 42):
    torch.manual_seed(seed)
    pack = voices[voice_name]
    ref_s = pack[min(max(len(ps) - 1, 0), len(pack) - 1)]
    with torch.no_grad():
        out = kmodel(ps, ref_s, speed=1.0, return_output=True)
    wav24 = out.audio.detach().cpu().numpy().astype(np.float32).squeeze()
    pred_dur = out.pred_dur.detach().cpu().numpy().astype(np.float32).squeeze() if getattr(out, "pred_dur", None) is not None else np.zeros(len(ps) + 2, dtype=np.float32)
    wav16 = audio_channel.resample_to_16k(wav24)
    return wav16, pred_dur, len(wav24) / audio_channel.SR_KOKORO

last_save = time.time()
total_clips = len(RUN_BATTERY) * len(RUN_SENDERS)
for si, s_name in enumerate(RUN_SENDERS):
    for bi, rec in enumerate(RUN_BATTERY):
        key = (rec["sent_key"], s_name)
        wav16, pred_dur, dur_s = render_kokoro_clip(rec["phonemes"], s_name, seed=1000 + rec["id"] * 10 + si)
        noisy16 = audio_channel.apply_channel(wav16, "room_10db", clip_key=f"{rec['sent_key']}:{s_name}")
        AUDIO_CACHE[key] = noisy16

        if key not in done_rhythm:
            # Voiced duration & rhythm metrics on clean audio
            peak = float(np.max(np.abs(wav16))) if len(wav16) else 0.0
            idx = np.where(np.abs(wav16) > max(0.01, 0.05 * peak))[0]
            voiced_s = float((idx[-1] - idx[0] + 1) / audio_channel.SR_ASR) if len(idx) else dur_s
            iv = rhythm_metrics.compute_interval_metrics(rec["phonemes"], pred_dur)
            bt = rhythm_metrics.compute_beat_strength(wav16, sr=audio_channel.SR_ASR)
            # True syllable count (each vowel in IPA = 1 CV syllable)
            n_syll = sum(1 for ch in rec["phonemes"] if ch in rhythm_metrics.VOWEL_CHARS)
            rhythm_rows.append({
                "sent_key": rec["sent_key"], "id": rec["id"], "template": rec["template"],
                "sender": s_name, "n_words": rec["n_words"], "n_syll": n_syll,
                "dur_s": round(dur_s, 4), "voiced_s": round(voiced_s, 4),
                "syll_per_sec": round(n_syll / max(voiced_s, 0.05), 3),
                "syll_per_sec_total": round(n_syll / max(dur_s, 0.05), 3),
                **iv, **bt,
            })
            done_rhythm.add(key)

        if time.time() - last_save > 600:
            pd.DataFrame(rhythm_rows).to_csv(rhythm_ckpt, index=False)
            last_save = time.time()
            print(f"[ckpt] Rendered {len(AUDIO_CACHE)}/{total_clips} clips ({time.time()-t_start:.0f}s)")

df_rhythm = pd.DataFrame(rhythm_rows)
df_rhythm.to_csv(rhythm_ckpt, index=False)
print(f"Rendered {len(AUDIO_CACHE)} clips in {time.time()-t_start:.1f}s. Mean syll/s={df_rhythm['syll_per_sec'].mean():.2f}, %V={df_rhythm['pct_v'].mean():.1f}")

# Free Kokoro GPU memory before loading Whisper
del kmodel, voices
gc.collect()
if torch.cuda.is_available():
    torch.cuda.empty_cache()


# %% cell 4
# Cell 4: Whisper large-v3-turbo (6 Receivers x 3 Prompt Modes) + E1-Weighted Viterbi Decoding (Checkpointed)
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

def batch_transcribe_safe(audios: list[np.ndarray], lang: str, prompts: list[str], batch_size: int = 16, max_prompt_toks: int = 224) -> list[str]:
    """Transcribe with per-item or shared prompts safely capped at Whisper's 224-token prompt window."""
    out_texts = []
    # Group by identical prompt to maximize GPU batching
    groups = collections.defaultdict(list)
    for i, p in enumerate(prompts):
        groups[p].append(i)
    results = [""] * len(audios)
    for prompt_str, idxs in groups.items():
        p_ids = w_proc.get_prompt_ids(prompt_str, return_tensors="pt")
        if p_ids.shape[-1] > max_prompt_toks:
            p_ids = p_ids[:max_prompt_toks]
        p_ids = p_ids.to(DEVICE)
        for b0 in range(0, len(idxs), batch_size):
            b_idxs = idxs[b0:b0+batch_size]
            b_aud = [audios[i] for i in b_idxs]
            feats = w_proc(b_aud, sampling_rate=16000, return_tensors="pt").input_features.to(
                DEVICE, dtype=w_model.dtype
            )
            with torch.no_grad():
                gen = w_model.generate(
                    feats,
                    language=lang,
                    task="transcribe",
                    prompt_ids=p_ids,
                    max_new_tokens=96,
                    do_sample=False,
                )
            dec = w_proc.batch_decode(gen, skip_special_tokens=True)
            for idx, txt in zip(b_idxs, dec):
                results[idx] = txt.strip()
    return results

def batch_transcript_to_25(texts: list[str], lang: str) -> list[list[int]]:
    """Fast batched espeak-ng G2P into the 25-phoneme ID space (reusing g2p_mapper)."""
    espeak_lang = g2p_mapper.ESPEAK_LANG_MAP[lang]
    cleaned = []
    empty_mask = []
    for t in texts:
        s = (t or "").strip()
        if lang == "ja" and s:
            s = g2p_mapper._ja_to_kana(s)
        if not s:
            cleaned.append("a")
            empty_mask.append(True)
        else:
            cleaned.append(s)
            empty_mask.append(False)
    try:
        ipas = phonemize(
            cleaned, language=espeak_lang, backend="espeak",
            strip=True, preserve_punctuation=False, with_stress=False, njobs=2,
        )
        if isinstance(ipas, str):
            ipas = [ipas]
    except Exception:
        ipas = [g2p_mapper.transcript_to_ipa(t, lang) for t in texts]
    out = []
    for ipa, is_empty in zip(ipas, empty_mask):
        if is_empty:
            out.append([])
        else:
            p25 = g2p_mapper.ipa_to_25(ipa)
            out.append([g2p_mapper.PHONEME_TO_ID[p] for p in p25 if p in g2p_mapper.PHONEME_TO_ID])
    return out

# Prepare flat clip list
CLIP_META = []
for s_name in RUN_SENDERS:
    for rec in RUN_BATTERY:
        CLIP_META.append((rec, s_name))
ALL_AUDIOS = [AUDIO_CACHE[(r["sent_key"], s)] for r, s in CLIP_META]

# Warm up Numba Viterbi once
_sub0 = np.array(E1_COSTS["en"]["sub_cost"], dtype=np.float32)
_del0 = np.array(E1_COSTS["en"]["del_cost"], dtype=np.float32)
_ins0 = np.array(E1_COSTS["en"]["ins_cost"], dtype=np.float32)
_ = decoder.viterbi_segment_stream(np.array([0, 20, 1, 20], dtype=np.int32), LEX_MAT, LEX_LENS, _sub0, _del0, _ins0)

# Decode all (prompt_mode x receiver) blocks with per-block Drive checkpointing
decode_frames = []
prefix = "smoke_" if SMOKE_TEST else ""
for mode in PROMPT_MODES:
    for rx in RUN_RECEIVERS:
        ckpt_path = CKPT_DIR / f"{prefix}decode_{mode}_{rx}.csv"
        if ckpt_path.exists():
            df_blk = pd.read_csv(ckpt_path)
            if len(df_blk) == len(CLIP_META):
                print(f"[resume] Loaded {ckpt_path.name} ({len(df_blk)} rows)")
                decode_frames.append(df_blk)
                continue

        tb = time.time()
        prompts = [get_prompt(r, mode, rx) for r, _ in CLIP_META]
        bs = 4 if mode == "context_primed" else 16
        texts = batch_transcribe_safe(ALL_AUDIOS, lang=rx, prompts=prompts, batch_size=bs)
        ph_seqs = batch_transcript_to_25(texts, lang=rx)

        sub_c = np.array(E1_COSTS[rx]["sub_cost"], dtype=np.float32)
        del_c = np.array(E1_COSTS[rx]["del_cost"], dtype=np.float32)
        ins_c = np.array(E1_COSTS[rx]["ins_cost"], dtype=np.float32)

        rows = []
        for (rec, s_name), txt, ph_ids in zip(CLIP_META, texts, ph_seqs):
            y_arr = np.array(ph_ids, dtype=np.int32)
            hyp_wids = decoder.viterbi_segment_stream(y_arr, LEX_MAT, LEX_LENS, sub_c, del_c, ins_c, word_penalty=0.25, max_len_slack=3)
            hyp_words = [IDX2ENTRY[int(i)]["word"] for i in hyp_wids]
            ref_words = tokenize_spelling(rec["spelling"])
            rows.append({
                "sent_key": rec["sent_key"], "id": rec["id"], "template": rec["template"],
                "neg_variant": rec["neg_variant"], "sender": s_name, "rx": rx, "prompt_mode": mode,
                "ref_words": " ".join(ref_words),
                "hyp_words": " ".join(hyp_words),
                "ref_gloss": rec["gloss"],
                "whisper_text": txt,
            })
        df_blk = pd.DataFrame(rows)
        df_blk.to_csv(ckpt_path, index=False)
        decode_frames.append(df_blk)
        print(f"[done+ckpt] mode={mode:14s} rx={rx} ({len(df_blk)} clips in {time.time()-tb:.1f}s)")

df_dec = pd.concat(decode_frames, ignore_index=True)
df_dec.to_csv(CKPT_DIR / f"{prefix}all_decodes.csv", index=False)
print(f"All decoding complete: {len(df_dec)} rows in {time.time()-t_w0:.1f}s.")

# Free Whisper GPU memory before loading LLM
del w_model, w_proc, AUDIO_CACHE, ALL_AUDIOS
gc.collect()
if torch.cuda.is_available():
    torch.cuda.empty_cache()


# %% cell 5
# Cell 5: Compute All Battery Metrics with Bootstrap 95% CIs
def score_trial(row) -> dict:
    ref = str(row["ref_words"]).split()
    hyp = str(row["hyp_words"]).split() if pd.notna(row["hyp_words"]) and str(row["hyp_words"]).strip() else []
    al = decoder.align_sequences(ref, hyp)
    word_acc = max(0.0, 1.0 - (al["subs"] + al["dels"] + al["ins"]) / max(len(ref), 1))
    exact_sent = 1.0 if ref == hyp else 0.0

    # Align pairs for component-level accuracy (root, role, source, particle)
    root_ok = root_tot = 0
    role_ok = role_tot = 0
    src_ok = src_tot = 0
    part_ok = part_tot = 0

    # Track per-ref-position aligned hypothesis word for modifier-NP agreement & negation
    ref_pos_hyp = []
    for rw, hw in al["pairs"]:
        if rw == "<INS>":
            continue
        ref_pos_hyp.append((rw, hw))
        re_ent = IDX2ENTRY[WORD2IDX[rw]]
        he_ent = IDX2ENTRY[WORD2IDX[hw]] if hw in WORD2IDX else None
        if re_ent["kind"] in ("noun_role", "verb_source"):
            root_tot += 1
            if he_ent and he_ent["root"] == re_ent["root"]:
                root_ok += 1
        if re_ent["kind"] == "noun_role":
            role_tot += 1
            if he_ent and he_ent["kind"] == "noun_role" and he_ent["suffix"] == re_ent["suffix"]:
                role_ok += 1
        elif re_ent["kind"] == "verb_source":
            src_tot += 1
            if he_ent and he_ent["kind"] == "verb_source" and he_ent["suffix"] == re_ent["suffix"]:
                src_ok += 1
        elif re_ent["kind"] == "particle":
            part_tot += 1
            if he_ent and he_ent["kind"] == "particle" and he_ent["suffix"] == re_ent["suffix"]:
                part_ok += 1

    # Modifier-NP agreement redundancy: consecutive noun_role words sharing the SAME role suffix
    # Role is recovered if AT LEAST ONE of the two repeated suffixes is right
    np_pair_tot = np_pair_ok = np_single_ok = 0
    i = 0
    while i < len(ref_pos_hyp) - 1:
        rw1, hw1 = ref_pos_hyp[i]
        rw2, hw2 = ref_pos_hyp[i + 1]
        e1 = IDX2ENTRY[WORD2IDX[rw1]]
        e2 = IDX2ENTRY[WORD2IDX[rw2]]
        if e1["kind"] == "noun_role" and e2["kind"] == "noun_role" and e1["suffix"] == e2["suffix"]:
            np_pair_tot += 1
            h1 = IDX2ENTRY[WORD2IDX[hw1]] if hw1 in WORD2IDX else None
            h2 = IDX2ENTRY[WORD2IDX[hw2]] if hw2 in WORD2IDX else None
            ok1 = bool(h1 and h1["kind"] == "noun_role" and h1["suffix"] == e1["suffix"])
            ok2 = bool(h2 and h2["kind"] == "noun_role" and h2["suffix"] == e2["suffix"])
            if ok1 or ok2:
                np_pair_ok += 1
            if ok2:
                np_single_ok += 1
            i += 2
        else:
            i += 1

    # Negation recovery: did hyp contain at least one "shoheme"?
    neg_recovered = np.nan
    if row["template"] in ("T8_negation", "T8_negation_single"):
        neg_recovered = 1.0 if "shoheme" in hyp else 0.0

    return {
        "word_acc": word_acc,
        "exact_sent": exact_sent,
        "root_acc": (root_ok / root_tot) if root_tot else np.nan,
        "role_acc": (role_ok / role_tot) if role_tot else np.nan,
        "source_acc": (src_ok / src_tot) if src_tot else np.nan,
        "particle_acc": (part_ok / part_tot) if part_tot else np.nan,
        "np_agree_tot": np_pair_tot,
        "np_agree_acc": (np_pair_ok / np_pair_tot) if np_pair_tot else np.nan,
        "np_head_only_acc": (np_single_ok / np_pair_tot) if np_pair_tot else np.nan,
        "neg_recovered": neg_recovered,
    }

scores_df = pd.DataFrame([score_trial(r) for _, r in df_dec.iterrows()])
df_scored = pd.concat([df_dec.reset_index(drop=True), scores_df], axis=1)
df_scored.to_csv(CKPT_DIR / f"{prefix}scored_trials.csv", index=False)

def boot_ci_str(series, n_boot=1000, seed=42):
    vals = series.dropna().to_numpy(dtype=np.float64)
    if len(vals) == 0:
        return np.nan, ""
    m = float(np.mean(vals))
    if len(vals) < 2:
        return round(m, 4), f"[{m:.3f}, {m:.3f}]"
    rng_b = np.random.default_rng(seed)
    idx = rng_b.integers(0, len(vals), size=(n_boot, len(vals)))
    bm = np.mean(vals[idx], axis=1)
    lo, hi = np.percentile(bm, [2.5, 97.5])
    return round(m, 4), f"[{lo:.3f}, {hi:.3f}]"

def summarize_group(df_in, group_cols):
    rows = []
    for keys, g in df_in.groupby(group_cols):
        if not isinstance(keys, tuple):
            keys = (keys,)
        rec = dict(zip(group_cols, keys))
        rec["n"] = len(g)
        for col in ["word_acc", "root_acc", "role_acc", "source_acc", "particle_acc", "exact_sent", "np_agree_acc", "np_head_only_acc", "neg_recovered"]:
            m, ci = boot_ci_str(g[col], n_boot=500 if SMOKE_TEST else 2000)
            rec[col] = m
            rec[f"{col}_ci"] = ci
        rows.append(rec)
    return pd.DataFrame(rows)

sum_by_mode = summarize_group(df_scored, ["prompt_mode"])
sum_by_rx = summarize_group(df_scored, ["prompt_mode", "rx"])
sum_by_tmpl = summarize_group(df_scored, ["prompt_mode", "template"])
sum_neg = summarize_group(df_scored[df_scored["template"].isin(["T8_negation", "T8_negation_single"])], ["prompt_mode", "template"])

sum_by_mode.to_csv(CKPT_DIR / f"{prefix}metrics_by_mode.csv", index=False)
sum_by_rx.to_csv(CKPT_DIR / f"{prefix}metrics_by_receiver.csv", index=False)
sum_by_tmpl.to_csv(CKPT_DIR / f"{prefix}metrics_by_template.csv", index=False)
sum_neg.to_csv(CKPT_DIR / f"{prefix}metrics_negation.csv", index=False)

rhythm_summary = pd.DataFrame([{
    "n_clips": len(df_rhythm),
    "syll_per_sec_voiced": round(df_rhythm["syll_per_sec"].mean(), 3),
    "syll_per_sec_total": round(df_rhythm["syll_per_sec_total"].mean(), 3),
    "pct_v": round(df_rhythm["pct_v"].mean(), 2),
    "delta_c_ms": round(df_rhythm["delta_c_ms"].mean(), 2),
    "npvi_v": round(df_rhythm["npvi_v"].mean(), 2),
    "npvi_c": round(df_rhythm["npvi_c"].mean(), 2),
    "beat_strength": round(df_rhythm["beat_strength"].mean(), 3),
    "mod_peak_hz": round(df_rhythm["mod_peak_hz"].mean(), 2),
}])
rhythm_summary.to_csv(CKPT_DIR / f"{prefix}rhythm_summary.csv", index=False)

print("=== BY PROMPT MODE ===")
print(sum_by_mode[["prompt_mode", "n", "word_acc", "root_acc", "role_acc", "source_acc", "particle_acc", "exact_sent", "np_agree_acc"]].to_string(index=False))
print("\n=== RHYTHM ===")
print(rhythm_summary.to_string(index=False))


# %% cell 6
# Cell 6: Simulated LLM Receiver (4-bit Qwen3-4B) on 100 Noisy Decodes (condition c: context_primed)
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

llm_ckpt = CKPT_DIR / f"{prefix}llm_receiver_eval.csv"
df_c = df_scored[df_scored["prompt_mode"] == "context_primed"].copy()

# Select 100 test sentences (or all 3 in SMOKE_TEST), balanced across templates, senders, receivers
n_llm = len(RUN_BATTERY) if SMOKE_TEST else min(100, df_c["sent_key"].nunique())
rng_llm = np.random.default_rng(123)
# Pick one (sender, rx) trial per sentence in a round-robin balanced way
sent_keys_ordered = sorted(df_c["sent_key"].unique())
if len(sent_keys_ordered) > n_llm:
    # Stratified sample of 100 sentence keys by template
    sk_meta = df_c[["sent_key", "template"]].drop_duplicates()
    chosen_keys = []
    for t, g in sk_meta.groupby("template"):
        k = max(1, int(round(len(g) * n_llm / len(sk_meta))))
        chosen_keys.extend(sorted(rng_llm.choice(g["sent_key"].to_numpy(), size=min(k, len(g)), replace=False)))
    chosen_keys = chosen_keys[:n_llm]
    while len(chosen_keys) < n_llm:
        rem = [k for k in sent_keys_ordered if k not in chosen_keys]
        chosen_keys.append(rem[0])
else:
    chosen_keys = sent_keys_ordered

llm_trials = []
for idx, sk in enumerate(chosen_keys):
    sub = df_c[df_c["sent_key"] == sk].reset_index(drop=True)
    llm_trials.append(sub.iloc[idx % len(sub)].to_dict())

# Build compact glossary string from lexicon_seed.csv
ROOT_GLOSS = dict(zip(df_seed["spelling"], df_seed["gloss"]))
GRAMMAR_HEADER = (
    "You decode noisy speech transcripts of a synthetic SOV language into its exact gloss.\n"
    "Rules:\n"
    "- Noun role suffixes: -ga=.AG (agent), -pa=.PT (patient), -ni=.RC (recipient), -de=.LC (location/instrument)\n"
    "- Verb source suffixes: -ko=.CTX (context), -ro=.WGT (weights), -ki=.TLD (told), -no=.MEM (memory), -ri=.DER (inferred)\n"
    "- Sentence-final particles: ka=NEW, da=SHR, ma=Q, ya=REQ, shi=CONFLICT, wa=YRS\n"
    "- Function words: shoheme=NOT, fevese=BUT (etc. in glossary)\n"
    "- Interjections: dariko=REPAIR, nomaki=ACK, pakino=WAIT, shinopa=CONTINUE\n"
    "Output ONLY the glossed sentence (space-separated tokens like: partner.AG page.PT decide.MEM NEW). No explanation.\n"
)

def build_prompt_for_trial(hyp_words_str: str, ref_words_str: str) -> str:
    # Include all roots appearing in hyp_words + ref_words + 25 distractor roots from lexicon_seed.csv
    toks = set(hyp_words_str.split()) | set(ref_words_str.split())
    roots = set()
    for w in toks:
        if w in WORD2IDX and IDX2ENTRY[WORD2IDX[w]]["root"]:
            roots.add(IDX2ENTRY[WORD2IDX[w]]["root"])
    # Add 25 deterministic distractors so the glossary is realistic yet fits fast in 4-bit context
    all_roots = sorted(ROOT_GLOSS.keys())
    extra = [r for r in all_roots if r not in roots][:25]
    gloss_lines = [f"{r}={ROOT_GLOSS[r]}" for r in sorted(roots | set(extra)) if r in ROOT_GLOSS]
    return (
        GRAMMAR_HEADER
        + "Glossary: " + ", ".join(gloss_lines) + "\n"
        + f"Noisy decode: {hyp_words_str}\n"
        + "Gloss:"
    )

# Load existing LLM checkpoint if resuming
llm_rows = []
done_sk = set()
if llm_ckpt.exists():
    df_lprev = pd.read_csv(llm_ckpt)
    llm_rows = df_lprev.to_dict("records")
    done_sk = set(df_lprev["sent_key"].tolist())
    print(f"[resume] Loaded {len(done_sk)}/{len(llm_trials)} LLM receiver evaluations.")

if len(done_sk) < len(llm_trials):
    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    loaded_id = LLM_MODEL_ID
    try:
        tok = AutoTokenizer.from_pretrained(LLM_MODEL_ID)
        llm = AutoModelForCausalLM.from_pretrained(LLM_MODEL_ID, quantization_config=bnb_cfg, device_map="auto")
    except Exception as e:
        print(f"Fallback to {LLM_FALLBACK_ID} ({e})")
        loaded_id = LLM_FALLBACK_ID
        tok = AutoTokenizer.from_pretrained(LLM_FALLBACK_ID)
        llm = AutoModelForCausalLM.from_pretrained(LLM_FALLBACK_ID, quantization_config=bnb_cfg, device_map="auto")
    llm.eval()
    print("Loaded LLM:", loaded_id)

    def normalize_gloss(s: str) -> str:
        # Strip thinking tags if Qwen3 emits them, take first non-empty line, normalize whitespace & pair annotations
        s = re.sub(r"<think>.*?</think>", "", s, flags=re.S).strip()
        line = next((ln.strip() for ln in s.splitlines() if ln.strip()), "")
        line = re.sub(r"\[PAIR=[^\]]+\]", "", line)
        return " ".join(line.split())

    def score_gloss_reconstruction(ref_g: str, pred_g: str) -> dict:
        rn = normalize_gloss(ref_g)
        pn = normalize_gloss(pred_g)
        rtoks = rn.split()
        ptoks = pn.split()
        exact = 1.0 if rtoks == ptoks else 0.0
        al = decoder.align_sequences(rtoks, ptoks)
        tok_acc = max(0.0, 1.0 - (al["subs"] + al["dels"] + al["ins"]) / max(len(rtoks), 1))
        # Category-level checks on aligned pairs
        role_ok = role_tot = src_ok = src_tot = part_ok = part_tot = root_ok = root_tot = 0
        ROLE_TAGS = {"AG", "PT", "RC", "LC"}
        SRC_TAGS = {"CTX", "WGT", "TLD", "MEM", "DER"}
        PART_TAGS = {"NEW", "SHR", "Q", "REQ", "CONFLICT", "YRS"}
        for r_t, p_t in al["pairs"]:
            if r_t == "<INS>":
                continue
            if "." in r_t:
                r_stem, r_tag = r_t.rsplit(".", 1)
                p_stem, p_tag = p_t.rsplit(".", 1) if "." in p_t else (p_t, "")
                root_tot += 1
                if r_stem == p_stem:
                    root_ok += 1
                if r_tag in ROLE_TAGS:
                    role_tot += 1
                    if p_tag == r_tag:
                        role_ok += 1
                elif r_tag in SRC_TAGS:
                    src_tot += 1
                    if p_tag == r_tag:
                        src_ok += 1
            elif r_t in PART_TAGS:
                part_tot += 1
                if p_t == r_t:
                    part_ok += 1
        return {
            "llm_exact": exact,
            "llm_tok_acc": tok_acc,
            "llm_root_acc": (root_ok / root_tot) if root_tot else np.nan,
            "llm_role_acc": (role_ok / role_tot) if role_tot else np.nan,
            "llm_source_acc": (src_ok / src_tot) if src_tot else np.nan,
            "llm_particle_acc": (part_ok / part_tot) if part_tot else np.nan,
        }

    for i, tr in enumerate(llm_trials):
        if tr["sent_key"] in done_sk:
            continue
        prompt_txt = build_prompt_for_trial(str(tr["hyp_words"]), str(tr["ref_words"]))
        msgs = [{"role": "user", "content": prompt_txt}]
        try:
            chat_str = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            chat_str = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inp = tok(chat_str, return_tensors="pt").to(llm.device)
        with torch.no_grad():
            out_ids = llm.generate(**inp, max_new_tokens=64, do_sample=False)
        gen_txt = tok.decode(out_ids[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)
        sc = score_gloss_reconstruction(tr["ref_gloss"], gen_txt)
        llm_rows.append({
            "sent_key": tr["sent_key"], "template": tr["template"],
            "sender": tr["sender"], "rx": tr["rx"], "llm_model": loaded_id,
            "hyp_words": tr["hyp_words"], "ref_gloss": tr["ref_gloss"],
            "pred_gloss": normalize_gloss(gen_txt), **sc,
        })
        done_sk.add(tr["sent_key"])
        if len(llm_rows) % 25 == 0:
            pd.DataFrame(llm_rows).to_csv(llm_ckpt, index=False)
            print(f"[ckpt] LLM receiver: {len(llm_rows)}/{len(llm_trials)}")

    del llm, tok
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

df_llm = pd.DataFrame(llm_rows)
df_llm.to_csv(llm_ckpt, index=False)
llm_summary = pd.DataFrame([{
    "n": len(df_llm),
    "llm_exact": round(df_llm["llm_exact"].mean(), 4),
    "llm_tok_acc": round(df_llm["llm_tok_acc"].mean(), 4),
    "llm_root_acc": round(df_llm["llm_root_acc"].mean(), 4),
    "llm_role_acc": round(df_llm["llm_role_acc"].mean(), 4),
    "llm_source_acc": round(df_llm["llm_source_acc"].mean(), 4),
    "llm_particle_acc": round(df_llm["llm_particle_acc"].mean(), 4),
}])
llm_summary.to_csv(CKPT_DIR / f"{prefix}llm_receiver_summary.csv", index=False)
print("=== LLM RECEIVER SUMMARY ===")
print(llm_summary.to_string(index=False))


# %% cell 7
# Cell 7: Summary (<=40 lines), Zip Results to Google Drive
import requests

lines = ["# Conlang Validation Battery Summary", ""]
lines.append("## 1. By Prompt Mode (room_10db, Whisper large-v3-turbo)")
lines.append("| Mode | n | Word | Root | Role | Source | Particle | Exact | NP-Agree |")
lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for _, r in sum_by_mode.iterrows():
    lines.append(
        f"| {r['prompt_mode']} | {int(r['n'])} | {r['word_acc']:.3f} | {r['root_acc']:.3f} | "
        f"{r['role_acc']:.3f} | {r['source_acc']:.3f} | {r['particle_acc']:.3f} | "
        f"{r['exact_sent']:.3f} | {r['np_agree_acc']:.3f} |"
    )

lines.append("")
lines.append("## 2. Doubled vs Single Negation (T8)")
lines.append("| Mode | Variant | Word | Neg-Recovered | Exact |")
lines.append("|---|---|---:|---:|---:|")
for _, r in sum_neg.iterrows():
    lines.append(f"| {r['prompt_mode']} | {r['template']} | {r['word_acc']:.3f} | {r['neg_recovered']:.3f} | {r['exact_sent']:.3f} |")

lines.append("")
lines.append("## 3. Speaking Rate & Rhythm")
rr = rhythm_summary.iloc[0]
lines.append(
    f"Voiced rate: **{rr['syll_per_sec_voiced']:.2f} syll/s** (total {rr['syll_per_sec_total']:.2f}) | "
    f"%V: **{rr['pct_v']:.1f}%** | delta-C: **{rr['delta_c_ms']:.1f} ms** | "
    f"nPVI-V: **{rr['npvi_v']:.1f}** | beat: **{rr['beat_strength']:.2f}** ({rr['mod_peak_hz']:.1f} Hz)"
)

lines.append("")
lines.append("## 4. Simulated LLM Receiver (condition c, 4-bit)")
lr = llm_summary.iloc[0]
lines.append(
    f"n={int(lr['n'])} | Exact gloss: **{lr['llm_exact']:.3f}** | Tok: **{lr['llm_tok_acc']:.3f}** | "
    f"Root: {lr['llm_root_acc']:.3f} | Role: {lr['llm_role_acc']:.3f} | "
    f"Source: {lr['llm_source_acc']:.3f} | Particle: {lr['llm_particle_acc']:.3f}"
)

lines = lines[:40]
summary_path = CKPT_DIR / f"{prefix}battery_summary.md"
summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

zip_path = DRIVE_ROOT / (f"smoke_{RESULTS_ZIP_NAME}" if SMOKE_TEST else RESULTS_ZIP_NAME)
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(CKPT_DIR.glob(f"{prefix}*")):
        if p.is_file() and p.suffix in (".csv", ".md"):
            zf.write(p, arcname=p.name)
print(f"\nZipped results -> {zip_path} ({zip_path.stat().st_size:,} bytes)")


