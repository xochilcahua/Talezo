"""Run wav2vec2 phoneme recoverability + prosody acoustic analysis on rendered clips."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import time
import numpy as np
import pandas as pd
import soundfile as sf
import torch
from scipy.signal import resample_poly
from transformers import AutoFeatureExtractor, Wav2Vec2ForCTC

from phoneme_catalog import ALL_PHONEMES, VOWELS, CONSONANTS

LAB_DIR = Path(__file__).resolve().parent
RESULTS_DIR = LAB_DIR / "results"
ASR_REPO = "facebook/wav2vec2-lv-60-espeak-cv-ft"

VOWEL_SET = {p.symbol for p in VOWELS}
CONSONANT_SET = {p.symbol for p in CONSONANTS}

# Map multi-character or espeak-specific ASR tokens to Kokoro canonical symbols
EXACT_MAP = {
    "tʃ": "ʧ", "tʃʰ": "ʧ", "tʃː": "ʧ", "tʃʲ": "ʧ", "tS": "ʧ",
    "dʒ": "ʤ", "dʒː": "ʤ", "dʒʲ": "ʤ", "dZ": "ʤ",
    "ts": "ʦ", "tsh": "ʦ", "tsː": "ʦ", "tsʲ": "ʦ",
    "dz": "ʣ", "dzː": "ʣ",
    "tɕ": "ʨ", "tɕh": "ʨ", "tɕʲ": "ʨ",
    "dʑ": "ʥ", "dʑʲ": "ʥ",
    "ts.": "ꭧ", "ts.h": "ꭧ",
    "s.": "ʂ",
    "eɪ": "A", "ei": "A", "ɛɪ": "A",
    "aɪ": "I", "ai": "I", "æi": "I", "əɪ": "I",
    "oʊ": "O", "ou": "O",
    "əʊ": "Q", "eʊ": "Q",
    "aʊ": "W", "ɑu": "W", "au": "W", "ɐ̃ʊ̃": "W",
    "ɔɪ": "Y", "oɪ": "Y",
    "ɯᵝ": "ɯ", "ɯᵝɯᵝ": "ɯ", "ɯɯ": "ɯ",
    "ä": "a", "ää": "a", "a.": "a",
    "e̞": "e", "e̞e̞": "e", "ee": "e",
    "o̞": "o", "o̞o̞": "o",
    "i.": "i", "i̪": "i", "u.": "u",
    "t̪": "t", "t[": "t", "t^": "t",
    "d[": "d", "d^": "d", "dˤ": "d", "dˤdˤ": "d",
    "s̪": "s", "s^": "s",
    "ɫ": "l", "l̩": "l", "ɭ": "l",
    "n̩": "n", "N": "ŋ",
    "r.": "ɹ", "r̩": "ɹ", "r̝": "r", "r̝̊": "r",
    "ʐ": "ɻ", "ʑ": "ʒ", "X": "χ", "ɵ": "ø", "ʉ": "u",
    "ɑ̃": "ɑ", "ã": "a", "ɔ̃": "ɔ", "ɛ̃": "ɛ", "œ̃": "œ", "ẽ": "e", "õ": "o", "ĩ": "i", "ũ": "u", "ũ": "u", "ɐ̃": "ɐ",
    "əl": "ə", "ər": "ɚ", "ɑːɹ": "ɑ", "ɔːɹ": "ɔ", "oːɹ": "o", "ɛɹ": "ɛ", "ɪɹ": "ɪ", "ʊɹ": "ʊ",
    "aɪɚ": "I", "aɪə": "I",
}


def normalize_asr_token(tok: str) -> str:
    """Normalize an espeak-wav2vec2 token to its closest Kokoro canonical symbol."""
    if not tok or tok in ("<pad>", "<s>", "</s>", "<unk>", "|", "??", "1"):
        return ""
    if tok in EXACT_MAP:
        return EXACT_MAP[tok]
    # Strip trailing tone digits (1-5), length (: / ː), palatalization (ʲ), aspiration (ʰ / h after stop)
    clean = re.sub(r"[12345ː:ʲʰ\"']", "", tok)
    if clean in EXACT_MAP:
        return EXACT_MAP[clean]
    if len(clean) == 2 and clean.endswith("h") and clean[0] in "ptkcbdɡqʈɖ":
        clean = clean[0]
    if clean in EXACT_MAP:
        return EXACT_MAP[clean]
    if clean in VOWEL_SET or clean in CONSONANT_SET:
        return clean
    # Strip combining diacritics and check first char / mapped form
    base = re.sub(r"[\u0300-\u036f]", "", clean)
    if base in EXACT_MAP:
        return EXACT_MAP[base]
    if base in VOWEL_SET or base in CONSONANT_SET:
        return base
    # For Mandarin triphthongs/diphthongs like "uei", "iɑ", "uo", pick last vowel or first vowel in VOWEL_SET
    for ch in reversed(base):
        if ch in VOWEL_SET:
            return ch
    for ch in base:
        if ch in CONSONANT_SET:
            return ch
    return base


def decode_ctc_greedy(ids: list[int], id_to_token: dict[int, str], pad_id: int) -> list[str]:
    out = []
    prev = None
    for idx in ids:
        if idx != prev and idx != pad_id:
            tok = id_to_token.get(idx, "")
            if tok and tok not in ("<pad>", "<s>", "</s>", "<unk>", "|"):
                out.append(tok)
        prev = idx
    return out


def estimate_f0_stats(audio: np.ndarray, sr: int = 24000) -> dict:
    """Simple autocorrelation F0 estimator for prosody pitch probes."""
    if len(audio) < sr // 10:
        return {"f0_mean_hz": 0.0, "f0_std_hz": 0.0, "f0_slope_hz_per_s": 0.0}
    win = int(0.04 * sr)
    hop = int(0.01 * sr)
    min_lag = int(sr / 450.0)
    max_lag = int(sr / 75.0)
    f0s = []
    times = []
    for start in range(0, len(audio) - win, hop):
        frame = audio[start : start + win].astype(np.float64)
        rms = np.sqrt(np.mean(frame ** 2))
        if rms < 0.02:
            continue
        frame = frame - np.mean(frame)
        corr = np.correlate(frame, frame, mode="full")[win - 1 :]
        if corr[0] <= 1e-8:
            continue
        seg = corr[min_lag:max_lag]
        if len(seg) == 0:
            continue
        peak_idx = int(np.argmax(seg))
        peak_val = seg[peak_idx] / corr[0]
        if peak_val > 0.45:
            lag = min_lag + peak_idx
            f0s.append(sr / lag)
            times.append(start / sr)
    if len(f0s) < 3:
        return {"f0_mean_hz": 0.0, "f0_std_hz": 0.0, "f0_slope_hz_per_s": 0.0}
    f0_arr = np.array(f0s)
    t_arr = np.array(times)
    slope = float(np.polyfit(t_arr, f0_arr, 1)[0]) if len(t_arr) >= 2 else 0.0
    return {
        "f0_mean_hz": round(float(np.mean(f0_arr)), 1),
        "f0_std_hz": round(float(np.std(f0_arr)), 1),
        "f0_slope_hz_per_s": round(slope, 1),
    }


def main() -> None:
    manifest_path = RESULTS_DIR / "render_manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    clips = manifest["clips"]

    print(f"Loading wav2vec2 phoneme recognizer ({ASR_REPO}) from local cache...")
    fe = AutoFeatureExtractor.from_pretrained(ASR_REPO, local_files_only=True)
    asr = Wav2Vec2ForCTC.from_pretrained(ASR_REPO, local_files_only=True).to("cpu").eval()
    with open(LAB_DIR / "asr_vocab.json", "r", encoding="utf-8") as f:
        asr_vocab = json.load(f)
    id_to_token = {v: k for k, v in asr_vocab.items()}
    pad_id = asr.config.pad_token_id

    print(f"Running phoneme recognition on {len(clips)} clips...")
    t0 = time.time()
    enriched = []
    confusion_counts = defaultdict(Counter)  # target_symbol -> Counter(heard_symbol)

    for idx, clip in enumerate(clips, 1):
        wav_path = RESULTS_DIR / clip["wav_rel"]
        raw_phones = []
        norm_phones = []
        hit_rate = None
        f0_stats = {}

        if wav_path.exists() and not clip["is_empty"]:
            audio_24k, sr = sf.read(wav_path, dtype="float32")
            audio_16k = resample_poly(audio_24k, 2, 3).astype(np.float32)
            inputs = fe(audio_16k, sampling_rate=16000, return_tensors="pt")
            with torch.no_grad():
                logits = asr(inputs.input_values).logits
            pred_ids = torch.argmax(logits, dim=-1)[0].tolist()
            raw_phones = decode_ctc_greedy(pred_ids, id_to_token, pad_id)
            norm_phones = [normalize_asr_token(t) for t in raw_phones]
            norm_phones = [t for t in norm_phones if t]

            if clip["category"] == "phoneme":
                target = clip["symbol"]
                if clip["kind"] == "consonant":
                    heard_relevant = [p for p in norm_phones if p in CONSONANT_SET]
                else:
                    heard_relevant = [p for p in norm_phones if p in VOWEL_SET]

                # Target hit rate (out of 3 expected occurrences per frame)
                # For Misaki flap T, accept ɾ or T as exact hit
                if target == "T":
                    hits = sum(1 for p in heard_relevant if p in ("T", "ɾ"))
                else:
                    hits = sum(1 for p in heard_relevant if p == target)
                hit_rate = round(min(hits, 3) / 3.0, 4)

                # Record confusions (non-target sounds heard in relevant class)
                if not heard_relevant:
                    confusion_counts[target]["<DROPPED>"] += 3
                else:
                    for p in heard_relevant:
                        confusion_counts[target][p] += 1
                    if hits < 3 and len(heard_relevant) < 3:
                        confusion_counts[target]["<DROPPED>"] += (3 - len(heard_relevant))
            else:
                # Prosody probe: measure F0 contour
                f0_stats = estimate_f0_stats(audio_24k, sr)
        else:
            if clip["category"] == "phoneme":
                hit_rate = 0.0
                confusion_counts[clip["symbol"]]["<EMPTY>"] += 3

        enriched.append(
            {
                **clip,
                "asr_raw": " ".join(raw_phones),
                "asr_norm": " ".join(norm_phones),
                "hit_rate": hit_rate,
                **f0_stats,
            }
        )
        if idx % 200 == 0 or idx == len(clips):
            elapsed = time.time() - t0
            rate = idx / max(elapsed, 0.01)
            eta = (len(clips) - idx) / max(rate, 0.01)
            print(f"  [{idx:4d}/{len(clips)}] {100*idx/len(clips):5.1f}% | {rate:.1f} clips/s | ETA {eta:.0f}s")

    # Save full enriched clip results
    with open(RESULTS_DIR / "analysis_clips.json", "w", encoding="utf-8") as f:
        json.dump(enriched, f, ensure_ascii=False, indent=2)

    # Aggregate phoneme-level summary
    df = pd.DataFrame([c for c in enriched if c["category"] == "phoneme"])
    rows = []
    for p in ALL_PHONEMES:
        sub = df[df["symbol"] == p.symbol]
        empty_rate = float(sub["is_empty"].mean())
        clip_rate = float((sub["clipping_ratio"] > 0.005).mean())
        mean_dur = float(sub["duration_s"].mean())
        std_dur = float(sub["duration_s"].std())
        mean_rms = float(sub["rms_db"].mean())
        std_rms = float(sub["rms_db"].std())

        # Renderability score (0-100): penalize empty, clipping, wild duration/loudness variance
        dur_cv = std_dur / max(mean_dur, 0.01)
        rend = 100.0 * (1.0 - empty_rate) - 25.0 * clip_rate - 15.0 * max(0.0, dur_cv - 0.25) - 2.0 * max(0.0, std_rms - 3.5)
        rend = round(float(np.clip(rend, 0.0, 100.0)), 1)

        # Recoverability scores
        recov_all = round(float(sub["hit_rate"].mean()) * 100.0, 1)
        by_voice = sub.groupby("voice")["hit_rate"].mean() * 100.0
        voices_passing = int((by_voice >= 50.0).sum())
        voices_strong = int((by_voice >= 66.0).sum())
        best_voice = str(by_voice.idxmax())
        best_voice_score = round(float(by_voice.max()), 1)
        worst_voice = str(by_voice.idxmin())
        worst_voice_score = round(float(by_voice.min()), 1)

        by_frame = (sub.groupby("frame")["hit_rate"].mean() * 100.0).round(1).to_dict()

        # Top confusions (excluding target itself)
        conf = confusion_counts[p.symbol].copy()
        if p.symbol == "T":
            conf.pop("T", None)
            conf.pop("ɾ", None)
        else:
            conf.pop(p.symbol, None)
        top_conf = ", ".join(f"{k}({v})" for k, v in conf.most_common(3)) if conf else "none"

        # Tier assignment (D07)
        if rend >= 80.0 and recov_all >= 60.0 and voices_passing >= 4:
            tier = "Tier 1"
        elif rend >= 70.0 and (recov_all >= 28.0 or voices_strong >= 2):
            tier = "Tier 2"
        else:
            tier = "Tier 3"

        rows.append(
            {
                "symbol": p.symbol,
                "codepoint": p.codepoint,
                "slug": p.slug,
                "kind": p.kind,
                "subgroup": p.subgroup,
                "ipa_desc": p.ipa_desc,
                "example": p.example,
                "tier": tier,
                "renderability": rend,
                "recoverability": recov_all,
                "voices_ge_50": voices_passing,
                "best_voice": f"{best_voice} ({best_voice_score:.0f}%)",
                "worst_voice": f"{worst_voice} ({worst_voice_score:.0f}%)",
                "frame_CV": by_frame.get("CV", None),
                "frame_VCV": by_frame.get("VCV", None),
                "frame_VC": by_frame.get("VC", None),
                "frame_ISO": by_frame.get("ISO", None),
                "mean_dur_s": round(mean_dur, 2),
                "mean_rms_db": round(mean_rms, 1),
                "empty_pct": round(empty_rate * 100.0, 1),
                "top_confusions": top_conf,
            }
        )

    summary_df = pd.DataFrame(rows).sort_values(
        by=["kind", "tier", "recoverability", "renderability"],
        ascending=[True, True, False, False],
    )
    summary_df.to_csv(RESULTS_DIR / "phoneme_summary.csv", index=False)

    # Save confusion matrix JSON
    conf_json = {k: dict(v.most_common(10)) for k, v in confusion_counts.items()}
    with open(RESULTS_DIR / "confusion_matrix.json", "w", encoding="utf-8") as f:
        json.dump(conf_json, f, ensure_ascii=False, indent=2)

    # Save prosody summary CSV
    pros_df = pd.DataFrame([c for c in enriched if c["category"] == "prosody"])
    pros_summary = (
        pros_df.groupby(["subgroup", "symbol", "ipa_desc", "phonemes"], as_index=False)
        .agg(
            mean_dur_s=("duration_s", "mean"),
            std_dur_s=("duration_s", "std"),
            mean_silence=("silence_ratio", "mean"),
            mean_rms_db=("rms_db", "mean"),
            mean_f0_hz=("f0_mean_hz", "mean"),
            mean_f0_std=("f0_std_hz", "mean"),
            mean_f0_slope=("f0_slope_hz_per_s", "mean"),
        )
        .round(3)
    )
    pros_summary.to_csv(RESULTS_DIR / "prosody_summary.csv", index=False)

    print("\n=== SUMMARY COUNTS ===")
    print(summary_df.groupby(["kind", "tier"]).size())
    print(f"\nAnalysis complete in {time.time() - t0:.1f}s! Outputs saved to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
