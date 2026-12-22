#!/usr/bin/env python3
"""Standalone validator for TalkingScupltures corpus v0.1.

Does NOT import generate_corpus.py. Independently loads lexicon_seed.csv and checks:
  1. Every conlang string: legal category suffixes, NP suffix agreement, doubled `shoheme`,
     legal sentence-final particle, no comma before particle, stressed particle IPA (when present).
  2. Zero held-out root leakage across BOTH user and assistant messages in train.jsonl.
  3. Zero held-out constructions in train.jsonl.
  4. Dialogue state-to-evidential and conflict-particle (`shi`) consistency directly from prompt state.
  5. Unique counts, particle/evidential distributions per kind, and `shi` >= 8% of statements.
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
_HERE = Path(__file__).resolve().parent
LEX_SEED = (_HERE / "lexicon_seed.csv") if (_HERE / "lexicon_seed.csv").exists() else (ROOT / "lexicon" / "lexicon_seed.csv")

ROLES = {"ga", "pa", "ni", "de"}
EVIDS = {"ko", "ro", "ki", "no", "ri"}
PARTS = {"ka", "da", "ma", "ya", "shi", "wa"}
PART_IPA_STRESSED = {"ka": "kˈa", "da": "dˈa", "ma": "mˈa", "ya": "jˈa", "shi": "ʃˈi", "wa": "wˈa"}
INTERJS = {"dariko, dariko.", "nomaki.", "pakino.", "shinopa."}
LINKERS = {"kuvela", "bozugo", "fevese", "shobusha", "hotobo", "shabuvu", "fagofa", "dohoze", "gomesho", "rishunu", "zawaka"}


def load_roots_independent() -> dict[str, str]:
    df = pd.read_csv(LEX_SEED)
    act = df[df["class"].isin(["N", "M", "V", "NV", "F"])]
    return dict(zip(act["spelling"].str.strip(), act["class"].str.strip()))


def extract_root(word: str, root_cls: dict[str, str]) -> tuple[str | None, str]:
    w = word.strip().rstrip(".,;!?")
    if w in root_cls and root_cls[w] == "F":
        return w, ""
    for suf in ROLES | EVIDS:
        if w.endswith(suf) and w[:-len(suf)] in root_cls:
            return w[:-len(suf)], suf
    if w in root_cls:
        return w, ""
    return None, ""


def validate_conlang_sentence(spelling: str, root_cls: dict[str, str], phonemes: str | None = None) -> tuple[bool, str, list[str], str]:
    """Validate one conlang utterance independently. Returns (ok, reason, evids, final_particle)."""
    s = spelling.strip()
    if s in INTERJS:
        return True, "ok_interj", [], ""

    if any(s.endswith(f", {p}.") for p in PARTS):
        return False, "comma_before_particle", [], ""

    clauses = [c.strip() for c in s.rstrip(".").split(";")]
    ph_clauses = [c.strip() for c in phonemes.strip().rstrip(".").split(";")] if phonemes else None
    if ph_clauses is not None and len(ph_clauses) != len(clauses):
        return False, "ipa_clause_count", [], ""

    last_toks = clauses[-1].split()
    if not last_toks or last_toks[-1] not in PARTS:
        return False, f"bad_particle:{last_toks[-1] if last_toks else ''}", [], ""
    final_part = last_toks[-1]
    if ph_clauses is not None:
        last_ph = ph_clauses[-1].split()
        if not last_ph or last_ph[-1] != PART_IPA_STRESSED[final_part]:
            return False, f"unstressed_particle_ipa:{last_ph[-1] if last_ph else ''}", [], final_part

    evids = []
    for ci, cl in enumerate(clauses):
        toks = cl.split()
        is_last = (ci == len(clauses) - 1)
        if not is_last:
            if not toks or toks[-1] not in LINKERS:
                return False, f"bad_linker:{toks[-1] if toks else ''}", evids, final_part
            body = toks[:-1]
        else:
            body = toks[:-1]

        parsed = []
        verb_idxs = []
        not_idxs = []
        for ti, raw_w in enumerate(body):
            w = raw_w.rstrip(",")
            if w in root_cls and root_cls[w] == "F":
                if w == "shoheme":
                    not_idxs.append(ti)
                parsed.append(("F", "", w))
                continue
            matched = False
            for suf in ROLES | EVIDS:
                if w.endswith(suf) and w[:-len(suf)] in root_cls:
                    rt = w[:-len(suf)]
                    cls = root_cls[rt]
                    if suf in ROLES and cls in ("N", "M", "NV"):
                        parsed.append((cls, suf, rt))
                        matched = True
                        break
                    if suf in EVIDS and cls in ("V", "NV"):
                        parsed.append(("V", suf, rt))
                        verb_idxs.append(ti)
                        evids.append(suf)
                        matched = True
                        break
            if not matched:
                return False, f"illegal_word:{w}", evids, final_part

        if len(verb_idxs) != 1:
            return False, f"verb_count:{len(verb_idxs)}", evids, final_part
        vi = verb_idxs[0]

        if len(not_idxs) not in (0, 2):
            return False, f"non_doubled_neg:{not_idxs}", evids, final_part
        if len(not_idxs) == 2 and not (not_idxs[0] == vi - 1 and not_idxs[1] == vi + 1):
            return False, f"misplaced_neg:{not_idxs}_v{vi}", evids, final_part

        for ti, (cls, suf, rt) in enumerate(parsed):
            if cls == "M":
                if ti + 1 >= len(parsed):
                    return False, f"dangling_mod:{rt}{suf}", evids, final_part
                ncls, nsuf, _ = parsed[ti + 1]
                if ncls not in ("N", "M", "NV") or nsuf != suf:
                    return False, f"np_agree_fail:{rt}{suf}->{ncls}{nsuf}", evids, final_part

    return True, "ok", evids, final_part


def parse_fact_sig(clause_str: str, root_cls: dict[str, str]) -> tuple[tuple[str, str] | None, str | None]:
    """Extract (slot=(ag, vb), val=pt) from a conlang fact string."""
    ag = pt = vb = None
    for raw_w in clause_str.replace(",", " ").replace(".", " ").split():
        rt, suf = extract_root(raw_w, root_cls)
        if not rt:
            continue
        cls = root_cls.get(rt, "")
        if suf == "ga" and cls in ("N", "NV"):
            ag = rt
        elif suf == "pa" and cls in ("N", "NV"):
            pt = rt
        elif suf in EVIDS and cls in ("V", "NV"):
            vb = rt
    if ag and vb:
        return (ag, vb), pt
    return None, None


def verify_dialogue_state_mapping(user_prompt: str, assistant_turn: str, root_cls: dict[str, str]) -> tuple[bool, str]:
    """Independently check that the dialogue turn's evidential & `shi` match the prompt's state."""
    asst = assistant_turn.strip()
    if asst in INTERJS:
        return True, "ok_interj"

    # Parse Context / Memory / Told lines from user prompt
    ctx_facts, mem_facts, told_facts = {}, {}, {}
    for line in user_prompt.splitlines():
        if line.startswith("Context:"):
            for item in line.split(":", 1)[1].split("|"):
                sl, vl = parse_fact_sig(item, root_cls)
                if sl:
                    ctx_facts[sl] = vl
        elif line.startswith("Memory:"):
            for item in line.split(":", 1)[1].split("|"):
                sl, vl = parse_fact_sig(item, root_cls)
                if sl:
                    mem_facts[sl] = vl
        elif line.startswith("Told:"):
            for item in line.split(":", 1)[1].split("|"):
                sl, vl = parse_fact_sig(item, root_cls)
                if sl:
                    told_facts[sl] = vl

    # Check primary clause of assistant turn
    first_clause = asst.split(";")[0]
    sl, vl = parse_fact_sig(first_clause, root_cls)
    ok, reason, evids, final_part = validate_conlang_sentence(asst, root_cls)
    if not ok:
        return False, reason
    ev = evids[0] if evids else ""

    # Verify evidential against visible prompt state under D41 precedence: ko > ki > no > ro > ri
    # (Conflict case: context & memory disagree on same slot -> assert context value with ko + shi)
    in_ctx = (sl in ctx_facts and ctx_facts[sl] == vl)
    in_told = (sl in told_facts and told_facts[sl] == vl)
    in_mem = (sl in mem_facts and mem_facts[sl] == vl)

    if in_ctx:
        if ev != "ko":
            return False, f"d41_precedence_expected_ko_got_{ev}"
    elif in_told:
        if ev != "ki":
            return False, f"d41_precedence_expected_ki_got_{ev}"
    elif in_mem:
        if ev != "no":
            return False, f"d41_precedence_expected_no_got_{ev}"
    else:
        if ev == "ko":
            return False, "ko_not_in_context"
        elif ev == "ki":
            return False, "ki_not_in_told"
        elif ev == "no":
            return False, "no_not_in_memory"
        elif ev == "ri":
            held_n = len(ctx_facts) + len(mem_facts) + len(told_facts)
            if held_n < 2:
                return False, "ri_fewer_than_2_facts"

    # Verify conflict particle `shi`: must have context and memory disagreeing on the same slot AND assert context value (`ko`)
    if final_part == "shi":
        if not (sl in ctx_facts and sl in mem_facts and ctx_facts[sl] != mem_facts[sl] and vl == ctx_facts[sl] and ev == "ko"):
            return False, "shi_without_real_ctx_mem_conflict"

    return True, "ok"


def check_text_for_heldout(text: str, heldout_roots: set[str], root_cls: dict[str, str]) -> list[str]:
    hits = []
    for raw in re.findall(r"[a-z]+", text.lower()):
        if raw in heldout_roots:
            hits.append(raw)
            continue
        for suf in ROLES | EVIDS:
            if raw.endswith(suf) and raw[:-len(suf)] in heldout_roots:
                hits.append(raw)
                break
    return hits


def validate_corpus_dir(out_dir: Path) -> dict:
    root_cls = load_roots_independent()
    manifest = json.loads((out_dir / "heldout" / "heldout_manifest.json").read_text(encoding="utf-8"))
    heldout_roots = set(manifest["heldout_roots"])
    heldout_consts = set(manifest["heldout_constructions"])

    train_rows = [json.loads(l) for l in open(out_dir / "train.jsonl", encoding="utf-8")]
    # 1. Check leakage, duplicates, syntax, state mapping, distributions
    leakage_count = 0
    const_leak = 0
    seen_pairs = set()
    dup_count = 0
    syn_pass = syn_tot = 0
    dlg_pass = dlg_tot = 0
    syn_errs = collections.Counter()
    dlg_errs = collections.Counter()

    evid_by_kind = collections.defaultdict(collections.Counter)
    part_by_kind = collections.defaultdict(collections.Counter)
    unique_by_kind = collections.defaultdict(set)
    unique_conlang = set()
    stmt_total = 0
    stmt_shi = 0

    for ex in train_rows:
        kind = ex["meta"]["kind"]
        u = ex["messages"][1]["content"]
        a = ex["messages"][2]["content"]

        # Leakage check on BOTH user and assistant
        if check_text_for_heldout(u, heldout_roots, root_cls) or check_text_for_heldout(a, heldout_roots, root_cls):
            leakage_count += 1
        if ex["meta"].get("construction") in heldout_consts:
            const_leak += 1

        if (u, a) in seen_pairs:
            dup_count += 1
        seen_pairs.add((u, a))
        unique_by_kind[kind].add((u, a))

        # Identify conlang string to validate
        con_str = None
        ph_str = ex["meta"].get("phonemes")
        if kind in ("en2con", "dialogue_turn", "denoise"):
            con_str = a
        elif kind in ("con2en", "con2gloss"):
            con_str = u

        if con_str is not None:
            unique_conlang.add(con_str.strip())
            ok, reason, evids, part = validate_conlang_sentence(con_str, root_cls, phonemes=ph_str)
            syn_tot += 1
            if ok:
                syn_pass += 1
            else:
                syn_errs[reason] += 1
            for ev in evids:
                evid_by_kind[kind][ev] += 1
            if part:
                part_by_kind[kind][part] += 1
                if part in ("ka", "da", "wa", "shi"):
                    stmt_total += 1
                    if part == "shi":
                        stmt_shi += 1

        if kind == "dialogue_turn":
            dok, dreason = verify_dialogue_state_mapping(u, a, root_cls)
            dlg_tot += 1
            if dok:
                dlg_pass += 1
            else:
                dlg_errs[dreason] += 1

    # Also validate heldout files syntax
    ho_syn_pass = ho_syn_tot = 0
    for fn in ("heldout_dialogues.jsonl", "heldout_constructions.jsonl", "heldout_roots.jsonl"):
        p = out_dir / "heldout" / fn
        if not p.exists():
            continue
        for line in open(p, encoding="utf-8"):
            ex = json.loads(line)
            k = ex["meta"]["kind"]
            if k.endswith("en2con") or k.endswith("dialogue_turn"):
                con_str = ex["messages"][2]["content"]
            else:
                u_txt = ex["messages"][1]["content"]
                con_str = u_txt.split("Conlang:", 1)[1].strip() if "Conlang:" in u_txt else u_txt
            ok, _, _, _ = validate_conlang_sentence(con_str, root_cls, phonemes=ex["meta"].get("phonemes"))
            ho_syn_tot += 1
            if ok:
                ho_syn_pass += 1

    return {
        "n_train": len(train_rows),
        "leakage_count": leakage_count,
        "const_leak": const_leak,
        "dup_count": dup_count,
        "unique_conlang_train": len(unique_conlang),
        "unique_by_kind": {k: len(v) for k, v in sorted(unique_by_kind.items())},
        "syn_pass": syn_pass,
        "syn_tot": syn_tot,
        "syn_errs": dict(syn_errs.most_common(5)),
        "dlg_pass": dlg_pass,
        "dlg_tot": dlg_tot,
        "dlg_errs": dict(dlg_errs.most_common(5)),
        "ho_syn_pass": ho_syn_pass,
        "ho_syn_tot": ho_syn_tot,
        "evid_by_kind": {k: dict(v) for k, v in sorted(evid_by_kind.items())},
        "part_by_kind": {k: dict(v) for k, v in sorted(part_by_kind.items())},
        "stmt_shi_pct": round(100.0 * stmt_shi / max(stmt_total, 1), 2),
    }


if __name__ == "__main__":
    res = validate_corpus_dir(ROOT / "generator" / "output")
    print(json.dumps(res, indent=2))
