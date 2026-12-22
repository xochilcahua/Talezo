#!/usr/bin/env python3
"""Deterministic evaluation suite for TalkingScupltures Pilot A (eval_model.py).

Supports any HuggingFace causal LM with an optional LoRA adapter path (`--lora`).
Greedy decode (`do_sample=False`), thinking disabled (`enable_thinking=False`),
2,000-resample bootstrap 95% CIs, exact `n` reported for every metric, and
automated pass/fail checks against the Pilot A go/no-go success bars.

Metrics:
  - con2gloss exact (heldout_dialogues + heldout_constructions)     [bar >= 90%]
  - en2con: validator pass [bar >= 95%], exact match, evid+part
  - dialogue_turn: validator pass, D41 evidential [bar >= 90%],
    shi precision/recall [bar >= 85%], ri vs ro [bar >= 75%], interjection
  - heldout_denoise: word accuracy vs identity baseline             [bar >= +15 pts]
  - heldout_roots (glossary): suffix, agreement, particle, form     [bar >= 85%]
    + 50 training-root controls reported separately                 [bar within 5 pts]
  - replay_en: token/exact accuracy & delta vs untrained baseline   [bar >= -5 pts]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import validate_corpus as vc

SUCCESS_BARS = {
    "con2gloss_exact": (">=", 0.90),
    "en2con_val_pass": (">=", 0.95),
    "dlg_d41_evid": (">=", 0.90),
    "dlg_shi_prec": (">=", 0.85),
    "dlg_shi_rec": (">=", 0.85),
    "dlg_ri_vs_ro": (">=", 0.75),
    "denoise_lift_vs_id": (">=", 0.15),
    "ho_roots_form": (">=", 0.85),
    "ho_roots_ctrl_gap_abs": ("<=", 0.05),
    "replay_delta_vs_base": (">=", -0.05),
}


def strip_thinking(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")


def word_accuracy(ref: str, hyp: str) -> float:
    rt = ref.strip().split()
    ht = hyp.strip().split()
    if not rt:
        return 0.0
    sm = difflib.SequenceMatcher(None, rt, ht)
    subs = dels = ins = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace":
            m = min(i2 - i1, j2 - j1)
            subs += m
            dels += (i2 - i1) - m
            ins += (j2 - j1) - m
        elif tag == "delete":
            dels += (i2 - i1)
        elif tag == "insert":
            ins += (j2 - j1)
    return float(max(0.0, 1.0 - (subs + dels + ins) / len(rt)))


def boot_ci(vals: list[float], n_boot: int = 2000, seed: int = 42) -> tuple[float, float, float]:
    arr = np.asarray([v for v in vals if v is not None and not np.isnan(v)], dtype=np.float64)
    if len(arr) == 0:
        return float("nan"), float("nan"), float("nan")
    m = float(np.mean(arr))
    if len(arr) < 2:
        return m, m, m
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    bm = np.mean(arr[idx], axis=1)
    lo, hi = np.percentile(bm, [2.5, 97.5])
    return m, float(lo), float(hi)


def load_eval_sets(corpus_dir: Path, subset: int = 300, seed: int = 42) -> dict[str, list[dict]]:
    """Load all 6 evaluation sets deterministically; subset=300 for checkpoints, subset=0 for full."""
    rng = np.random.default_rng(seed)
    ho_dir = corpus_dir / "heldout"

    def read_jl(p: Path) -> list[dict]:
        return [json.loads(l) for l in open(p, encoding="utf-8")] if p.exists() else []

    ho_dlg = read_jl(ho_dir / "heldout_dialogues.jsonl")
    ho_con = read_jl(ho_dir / "heldout_constructions.jsonl")
    ho_rts = read_jl(ho_dir / "heldout_roots.jsonl")
    ho_den = read_jl(ho_dir / "heldout_denoise.jsonl")
    rep_en = read_jl(corpus_dir / "replay_en.jsonl")

    sets = {
        "con2gloss": [x for x in ho_dlg + ho_con if x["meta"]["kind"].endswith("con2gloss")],
        "en2con": [x for x in ho_dlg + ho_con if x["meta"]["kind"].endswith("en2con")],
        "dialogue_turn": [x for x in ho_dlg if x["meta"]["kind"].endswith("dialogue_turn")],
        "heldout_denoise": ho_den,
        "heldout_roots_new": [x for x in ho_rts if x["meta"]["kind"] == "ho_root_en2con"],
        "heldout_roots_ctrl": [x for x in ho_rts if x["meta"]["kind"] == "ho_root_ctrl_en2con"],
        "replay_en": rep_en,
    }
    if subset and subset > 0:
        for k, items in sets.items():
            if len(items) > subset:
                idxs = sorted(rng.choice(len(items), size=subset, replace=False))
                sets[k] = [items[i] for i in idxs]
    return sets


def generate_predictions(model, tokenizer, items: list[dict], batch_size: int = 16, max_new_tokens: int = 80) -> list[str]:
    """Greedy decode with thinking disabled."""
    import torch

    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    prompts = []
    for ex in items:
        msgs = ex["messages"][:2]  # system + user
        try:
            p = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            p = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        prompts.append(p)

    preds = []
    for i in range(0, len(prompts), batch_size):
        batch = prompts[i:i + batch_size]
        enc = tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024).to(model.device)
        in_len = enc["input_ids"].shape[1]
        with torch.no_grad():
            out = model.generate(
                **enc,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        dec = tokenizer.batch_decode(out[:, in_len:], skip_special_tokens=True)
        preds.extend([strip_thinking(t) for t in dec])
    return preds


def score_all_sets(
    eval_sets: dict[str, list[dict]],
    preds_by_set: dict[str, list[str]],
    root_cls: dict[str, str],
    base_replay_acc: float | None = None,
) -> tuple[pd.DataFrame, list[dict]]:
    """Score predictions deterministically with bootstrap 95% CIs and return (metrics_df, samples_100)."""
    rows = []
    samples = []

    def add_metric(suite: str, name: str, vals: list[float]):
        m, lo, hi = boot_ci(vals)
        bar = SUCCESS_BARS.get(name)
        passed = ""
        if bar and not np.isnan(m):
            op, thr = bar
            passed = "PASS" if ((m >= thr) if op == ">=" else (m <= thr)) else "FAIL"
        rows.append({
            "suite": suite, "metric": name, "n": len([v for v in vals if v is not None and not np.isnan(v)]),
            "value": round(m, 4) if not np.isnan(m) else np.nan,
            "ci_lo": round(lo, 4) if not np.isnan(lo) else np.nan,
            "ci_hi": round(hi, 4) if not np.isnan(hi) else np.nan,
            "bar": f"{bar[0]}{bar[1]}" if bar else "",
            "status": passed,
        })

    # 1. con2gloss exact
    if "con2gloss" in eval_sets:
        exacts = []
        for ex, pred in zip(eval_sets["con2gloss"], preds_by_set["con2gloss"]):
            ref = ex["messages"][2]["content"].strip()
            exacts.append(1.0 if pred.strip() == ref else 0.0)
        add_metric("con2gloss", "con2gloss_exact", exacts)

    # 2. en2con: validator pass, exact match, evidential+particle correct
    if "en2con" in eval_sets:
        vpass, exacts, evpt = [], [], []
        for ex, pred in zip(eval_sets["en2con"], preds_by_set["en2con"]):
            ref = ex["messages"][2]["content"].strip()
            ok, _, p_ev, p_pt = vc.validate_conlang_sentence(pred, root_cls)
            _, _, r_ev, r_pt = vc.validate_conlang_sentence(ref, root_cls)
            vpass.append(1.0 if ok else 0.0)
            exacts.append(1.0 if pred.strip() == ref else 0.0)
            evpt.append(1.0 if (p_ev[:1] == r_ev[:1] and p_pt == r_pt) else 0.0)
        add_metric("en2con", "en2con_val_pass", vpass)
        add_metric("en2con", "en2con_exact", exacts)
        add_metric("en2con", "en2con_evid_part", evpt)

    # 3. dialogue_turn: validator pass, D41 evidential, shi prec/rec, ri vs ro, interjection
    if "dialogue_turn" in eval_sets:
        vpass, d41_ok, shi_tp_p, shi_tp_r, ri_ro, interj_ok = [], [], [], [], [], []
        for ex, pred in zip(eval_sets["dialogue_turn"], preds_by_set["dialogue_turn"]):
            usr = ex["messages"][1]["content"]
            ref = ex["messages"][2]["content"].strip()
            is_ij = ref in vc.INTERJS
            ok, _, p_ev, p_pt = vc.validate_conlang_sentence(pred, root_cls)
            _, _, r_ev, r_pt = vc.validate_conlang_sentence(ref, root_cls)
            vpass.append(1.0 if ok else 0.0)
            if is_ij:
                interj_ok.append(1.0 if pred.strip() == ref else 0.0)
            else:
                dok, _ = vc.verify_dialogue_state_mapping(usr, pred, root_cls)
                d41_ok.append(1.0 if (dok and p_ev[:1] == r_ev[:1]) else 0.0)
                if p_pt == "shi":
                    shi_tp_p.append(1.0 if r_pt == "shi" else 0.0)
                if r_pt == "shi":
                    shi_tp_r.append(1.0 if p_pt == "shi" else 0.0)
                if r_ev and r_ev[0] in ("ri", "ro"):
                    ri_ro.append(1.0 if (p_ev and p_ev[0] == r_ev[0]) else 0.0)
        add_metric("dialogue_turn", "dlg_val_pass", vpass)
        add_metric("dialogue_turn", "dlg_d41_evid", d41_ok)
        add_metric("dialogue_turn", "dlg_shi_prec", shi_tp_p)
        add_metric("dialogue_turn", "dlg_shi_rec", shi_tp_r)
        add_metric("dialogue_turn", "dlg_ri_vs_ro", ri_ro)
        add_metric("dialogue_turn", "dlg_interj", interj_ok)

    # 4. heldout_denoise: word accuracy vs identity baseline
    if "heldout_denoise" in eval_sets:
        w_mod, w_id, lifts = [], [], []
        for ex, pred in zip(eval_sets["heldout_denoise"], preds_by_set["heldout_denoise"]):
            noisy = ex["messages"][1]["content"].strip()
            ref = ex["messages"][2]["content"].strip()
            wm = word_accuracy(ref, pred)
            wi = word_accuracy(ref, noisy)
            w_mod.append(wm); w_id.append(wi); lifts.append(wm - wi)
        add_metric("heldout_denoise", "denoise_word_acc", w_mod)
        add_metric("heldout_denoise", "denoise_identity_acc", w_id)
        add_metric("heldout_denoise", "denoise_lift_vs_id", lifts)

    # 5. heldout_roots (glossary new + training-root controls)
    form_new_mean = form_ctrl_mean = float("nan")
    for s_key, label in [("heldout_roots_new", "ho_roots"), ("heldout_roots_ctrl", "ho_roots_ctrl")]:
        if s_key not in eval_sets:
            continue
        forms, parts, exacts = [], [], []
        for ex, pred in zip(eval_sets[s_key], preds_by_set[s_key]):
            ref = ex["messages"][2]["content"].strip()
            ok, _, p_ev, p_pt = vc.validate_conlang_sentence(pred, root_cls)
            _, _, r_ev, r_pt = vc.validate_conlang_sentence(ref, root_cls)
            # Form correct = valid suffix/agreement/particle AND matching evidential+particle
            f_ok = 1.0 if (ok and p_ev[:1] == r_ev[:1] and p_pt == r_pt) else 0.0
            forms.append(f_ok)
            parts.append(1.0 if p_pt == r_pt else 0.0)
            exacts.append(1.0 if pred.strip() == ref else 0.0)
        add_metric(s_key, f"{label}_form", forms)
        add_metric(s_key, f"{label}_part", parts)
        add_metric(s_key, f"{label}_exact", exacts)
        if s_key == "heldout_roots_new":
            form_new_mean = float(np.mean(forms)) if forms else float("nan")
        else:
            form_ctrl_mean = float(np.mean(forms)) if forms else float("nan")
    if not np.isnan(form_new_mean) and not np.isnan(form_ctrl_mean):
        gap = abs(form_new_mean - form_ctrl_mean)
        rows.append({
            "suite": "heldout_roots", "metric": "ho_roots_ctrl_gap_abs",
            "n": len(eval_sets.get("heldout_roots_ctrl", [])),
            "value": round(gap, 4), "ci_lo": round(gap, 4), "ci_hi": round(gap, 4),
            "bar": "<=0.05", "status": "PASS" if gap <= 0.05 else "FAIL",
        })

    # 6. replay_en: token accuracy & delta vs untrained baseline
    if "replay_en" in eval_sets:
        tok_accs = [
            word_accuracy(ex["messages"][2]["content"], pred)
            for ex, pred in zip(eval_sets["replay_en"], preds_by_set["replay_en"])
        ]
        add_metric("replay_en", "replay_en_tok_acc", tok_accs)
        if base_replay_acc is not None:
            deltas = [v - base_replay_acc for v in tok_accs]
            add_metric("replay_en", "replay_delta_vs_base", deltas)

    # Collect 100 diverse samples across suites
    per_suite = max(1, 100 // max(len(eval_sets), 1))
    for sk, items in eval_sets.items():
        for ex, pred in list(zip(items, preds_by_set.get(sk, [])))[:per_suite]:
            samples.append({
                "suite": sk, "kind": ex["meta"].get("kind", ""),
                "user": ex["messages"][1]["content"],
                "ref": ex["messages"][2]["content"],
                "pred": pred,
            })
    return pd.DataFrame(rows), samples[:100]


def run_eval_cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-4B")
    ap.add_argument("--lora", default="")
    ap.add_argument("--corpus-dir", default="corpus")
    ap.add_argument("--subset", type=int, default=300)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--out-csv", default="eval_results.csv")
    ap.add_argument("--out-samples", default="samples.jsonl")
    ap.add_argument("--base-replay", type=float, default=None)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, quantization_config=bnb, device_map="auto")
    if args.lora:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, args.lora)
    model.eval()

    root_cls = vc.load_roots_independent()
    eval_sets = load_eval_sets(Path(args.corpus_dir), subset=args.subset)
    preds = {k: generate_predictions(model, tok, v, batch_size=args.batch_size) for k, v in eval_sets.items()}
    df, samples = score_all_sets(eval_sets, preds, root_cls, base_replay_acc=args.base_replay)
    df.to_csv(args.out_csv, index=False)
    with open(args.out_samples, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    print(df.to_string(index=False))


if __name__ == "__main__":
    run_eval_cli()
