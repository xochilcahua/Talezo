#!/usr/bin/env python3
"""Part A (Deterministic Python Scorer) of the Hybrid Personality Moderator.

1. Hard Gate: Enforces Talezo v1.0 grammar (`validator.py`), valency plausibility
   (`audit_suite.check_plausibility`), genderless default, and zero 3rd-person
   self-narration / self-quoting (`<self>ga` or `duhisha; ... lohoshaki`).
2. Continuous Target-Band Scoring (context-weighted by scenario family):
   Maps continuous Personality Seed coefficients in [-0.85, +0.85] to smooth
   objective linguistic targets on Talezo text (word count, question/initiative rate,
   difrasismo/comma pairs, conflict/negation markers, evidential/confidence rigor,
   and memory `-no` / peer-addressing rate).
"""

import math
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "talezo" / "evaluation"))
import audit_suite  # noqa: E402
import validator  # noqa: E402

CONFIDENCE_WORDS = {"bezira", "muhoga", "yobiwi"}
CAUSAL_LINKERS = {"bozugo", "shobusha", "hotobo", "fevese", "fagofa"}
DISAGREE_ROOTS = {"lofiwe", "raguwa", "mekachi", "shoheme"}
AGREE_ROOTS = {"fushelu", "chupoza", "zuhavo"}

# Context weights by scenario family so traits are graded where they naturally appear
FAMILY_WEIGHTS = {
    "epistemic_debate": {
        "extraversion_len": 0.15,
        "agreeableness_stance": 0.35,
        "conscientiousness_rigor": 0.35,
        "openness_style": 0.10,
        "attachment_memory": 0.05,
    },
    "open_room_chat": {
        "extraversion_len": 0.35,
        "agreeableness_stance": 0.15,
        "conscientiousness_rigor": 0.10,
        "openness_style": 0.30,
        "attachment_memory": 0.10,
    },
    "interruption_friction": {
        "extraversion_len": 0.25,
        "agreeableness_stance": 0.40,
        "conscientiousness_rigor": 0.15,
        "openness_style": 0.10,
        "attachment_memory": 0.10,
    },
    "silence_disappearance": {
        "extraversion_len": 0.20,
        "agreeableness_stance": 0.10,
        "conscientiousness_rigor": 0.15,
        "openness_style": 0.15,
        "attachment_memory": 0.40,
    },
}


def gaussian_band(observed: float, target: float, sigma: float) -> float:
    return math.exp(-0.5 * ((observed - target) / sigma) ** 2)


def extract_features(text: str) -> dict:
    clean = re.sub(r"[.;,:?]", " ", text)
    words = [w for w in clean.split() if w]
    n_words = len(words)
    n_clauses = max(1, text.count(";") + text.count("."))
    has_question = text.rstrip().endswith(" ma.")
    has_shi = text.rstrip().endswith(" shi.")
    has_da = text.rstrip().endswith(" da.")
    has_comma_pair = "," in text
    n_no = len(re.findall(r"[a-z]{4,}no\b", text))
    n_non_ko = len(re.findall(r"[a-z]{4,}(no|ro|ri|ki)\b", text))
    n_conf = sum(1 for w in words if w in CONFIDENCE_WORDS)
    n_link = sum(1 for w in words if w in CAUSAL_LINKERS)
    n_disagree = sum(1 for w in words if any(w.startswith(r) for r in DISAGREE_ROOTS)) + int(has_shi)
    n_agree = sum(1 for w in words if any(w.startswith(r) for r in AGREE_ROOTS)) + int(has_da)
    n_peer_addr = len(re.findall(r"\b(lufopi|[a-z]{4})(ni|pa)\b", text))
    return {
        "n_words": n_words,
        "n_clauses": n_clauses,
        "has_question": has_question,
        "has_shi": has_shi,
        "has_da": has_da,
        "has_comma_pair": has_comma_pair,
        "n_no": n_no,
        "n_non_ko": n_non_ko,
        "n_conf": n_conf,
        "n_link": n_link,
        "n_disagree": n_disagree,
        "n_agree": n_agree,
        "n_peer_addr": n_peer_addr,
    }


def hard_gate(text: str, self_handle: str) -> tuple[bool, list[str]]:
    reasons = []
    v = validator.validate_utterance(text)
    if not v.get("ok"):
        reasons.append("grammar_fail")
        return False, reasons
    if not audit_suite.check_plausibility(text).get("ok"):
        reasons.append("plausibility_fail")
    if not audit_suite.check_genderless(text).get("ok"):
        reasons.append("gender_leak")
    if re.search(rf"\b{re.escape(self_handle)}ga\b", text):
        reasons.append("3rd_person_self")
    if "duhisha;" in text and "lohoshaki" in text:
        reasons.append("self_duhisha")
    return len(reasons) == 0, reasons


def score_candidate(text: str, seed: dict, family: str) -> dict:
    ok, fail_reasons = hard_gate(text, seed["handle"])
    feats = extract_features(text)
    if not ok:
        return {"hard_pass": False, "fail_reasons": fail_reasons, "score": 0.0, "features": feats, "subscores": {}}

    t = seed["traits"]
    sn = seed["sensitivities"]

    # 1. Extraversion -> smooth target word count band (from ~6 words at -0.85 to ~16 words at +0.85)
    target_words = 11.0 + 6.0 * t["extraversion"]
    s_extra = gaussian_band(feats["n_words"], target_words, sigma=4.5)

    # 2. Agreeableness -> balance of alignment vs pushback/negation/shi
    stance_obs = (feats["n_agree"] - feats["n_disagree"]) / max(1.0, feats["n_agree"] + feats["n_disagree"])
    s_agree = gaussian_band(stance_obs, t["agreeableness"], sigma=0.65)

    # 3. Conscientiousness -> epistemic rigor (non-ko evidentials, confidence words, causal linkers)
    rigor_obs = min(1.0, (feats["n_non_ko"] + feats["n_conf"] + feats["n_link"]) / 3.0) * 2.0 - 1.0
    s_consc = gaussian_band(rigor_obs, t["conscientiousness"], sigma=0.75)

    # 4. Openness -> stylistic richness (difrasismo comma pairs, multi-clause complexity)
    open_obs = min(1.0, (int(feats["has_comma_pair"]) + min(2, feats["n_clauses"] - 1) * 0.5)) * 2.0 - 1.0
    s_open = gaussian_band(open_obs, t["openness"], sigma=0.80)

    # 5. Attachment anxiety -> memory clinging (-no), peer addressing, and questioning (ma)
    anx_obs = min(1.0, (feats["n_no"] * 0.5 + int(feats["has_question"]) * 0.5 + min(1, feats["n_peer_addr"]) * 0.3)) * 2.0 - 1.0
    s_anx = gaussian_band(anx_obs, sn["attachment_anxiety"], sigma=0.80)

    subscores = {
        "extraversion_len": round(s_extra, 3),
        "agreeableness_stance": round(s_agree, 3),
        "conscientiousness_rigor": round(s_consc, 3),
        "openness_style": round(s_open, 3),
        "attachment_memory": round(s_anx, 3),
    }
    weights = FAMILY_WEIGHTS.get(family, FAMILY_WEIGHTS["open_room_chat"])
    total = sum(weights[k] * subscores[k] for k in weights)
    return {
        "hard_pass": True,
        "fail_reasons": [],
        "score": round(total, 4),
        "features": feats,
        "subscores": subscores,
    }
