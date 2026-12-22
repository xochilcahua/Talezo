#!/usr/bin/env python3
"""Layer 5 - Multi-Turn Discourse & Local Coherence Validator for Talezo v1.0.

Evaluates multi-turn conversational structure using Talezo's explicit morphology:
  1. Exact Barzilay-Lapata Entity Grid built from Talezo's explicit role endings:
     `ga` -> `S`, `pa`/`ni` -> `O`, `de` -> `X`, absent -> `-`
     (`entity_grid_continuity`, `entity_grid_transitions` summing to 1.0)
  2. TAACO Adjacent-Turn Content-Root Jaccard Overlap (`adj_turn_overlap_mean`,
     flagging topic drift < 0.08 or parroting > 0.55)
  3. `ma` Question-Answer Adjacency Rate (`qa_adjacency_rate`)
  4. Clause-Level Deictic Pronoun-Echo Rate (`pronoun_echo_rate`, `pronoun_echo_count`)
     catching `bileti`/`lufopi` failure to invert across speaker changes in `ma -> answer` pairs

Zero third-party dependencies (Python 3 standard library + sibling modules only).
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any, Iterable

VALIDATORS_DIR = Path(__file__).resolve().parent
if str(VALIDATORS_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATORS_DIR))

import layer1_grammar  # type: ignore[import-not-found]
import validator  # type: ignore[import-not-found]

_DEICTIC_PRONOUNS: frozenset[str] = frozenset({"bileti", "lufopi"})
_DEICTIC_INVERSE: dict[str, str] = {"bileti": "lufopi", "lufopi": "bileti"}
_ENTITY_CLASSES: frozenset[str] = frozenset({"N", "NV", "NAME", "CODE"})
_CONTENT_CLASSES: frozenset[str] = frozenset({"N", "V", "NV", "M", "M_PRED", "M_BARE", "NAME", "CODE"})
_ROLE_TO_GRID: dict[str, str] = {"ga": "S", "pa": "O", "ni": "O", "de": "X"}
_GRID_PRIORITY: dict[str, int] = {"S": 3, "O": 2, "X": 1}


def _extract_turn_discourse_info(
    utterances: list[str],
    lexicon: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Parse all utterances in a turn into entity roles, content roots, particles, and clause info."""
    entities: dict[str, str] = {}
    content_roots: set[str] = set()
    particles: list[str] = []
    ma_clauses: list[tuple[set[str], set[str]]] = []   # (pred_roots, ga_deictic_pronouns)
    ans_clauses: list[tuple[set[str], set[str]]] = []  # (pred_roots, ga_deictic_pronouns)

    for utt in utterances:
        vres = validator.validate_utterance(utt, lexicon)
        if not vres["ok"]:
            # Fallback content roots for unparsed utterances
            suffixes = validator.ROLES | validator.EVIDS
            for raw in utt.split():
                w = raw.strip(",;.")
                if not w:
                    continue
                rt = w[:-2] if (len(w) > 2 and w[-2:] in suffixes) else w
                if rt in lexicon and lexicon[rt].get("type") != "F" and rt not in _DEICTIC_PRONOUNS:
                    content_roots.add(rt)
            continue

        fp = vres.get("final_particle", "")
        if fp:
            particles.append(fp)
        elif vres.get("constructions") == ["interjection"]:
            particles.append("INTERJ")
        elif vres.get("is_veiled"):
            particles.append("VEILED")

        if vres.get("is_veiled"):
            continue

        is_ma_utt = fp == "ma"
        for cl in vres.get("clauses", []):
            toks = cl.get("tokens", [])
            eff = cl.get("effective_roles", [])
            ps = cl.get("pred_span")
            pred_roots: set[str] = set()
            if ps is not None:
                for pi in range(ps[0], ps[1] + 1):
                    pred_roots.add(toks[pi]["root"])

            ga_deictics: set[str] = set()
            for tok, er in zip(toks, eff):
                rt = tok.get("root", "")
                cls = tok.get("class", "")
                if not rt:
                    continue
                if rt in _DEICTIC_PRONOUNS and er == "ga":
                    ga_deictics.add(rt)
                if cls in _ENTITY_CLASSES and er in _ROLE_TO_GRID and rt not in _DEICTIC_PRONOUNS:
                    grid_role = _ROLE_TO_GRID[er]
                    prev = entities.get(rt)
                    if prev is None or _GRID_PRIORITY[grid_role] > _GRID_PRIORITY[prev]:
                        entities[rt] = grid_role
                if cls in _CONTENT_CLASSES and rt not in _DEICTIC_PRONOUNS:
                    content_roots.add(rt)

            if pred_roots:
                if is_ma_utt:
                    ma_clauses.append((pred_roots, ga_deictics))
                else:
                    ans_clauses.append((pred_roots, ga_deictics))

    return {
        "entities": entities,
        "content_roots": content_roots,
        "particles": particles,
        "ma_clauses": ma_clauses,
        "ans_clauses": ans_clauses,
    }


def evaluate_layer5(
    records: Iterable[Any],
    lexicon: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Evaluate Layer 5 (Multi-Turn Discourse & Local Coherence)."""
    lex = validator._resolve_lexicon(lexicon)
    norm_records = layer1_grammar.normalize_records(records)

    transition_counts: collections.Counter[str] = collections.Counter()
    jaccard_scores: list[float] = []
    multi_turn_records = 0
    adjacent_pairs = 0

    qa_question_count = 0
    qa_answered_count = 0

    pronoun_echo_pairs = 0
    pronoun_echo_count = 0
    pronoun_echo_examples: list[dict[str, Any]] = []

    for rec_idx, rec in enumerate(norm_records):
        turns = rec["turns"]
        if len(turns) < 2:
            continue
        multi_turn_records += 1
        parsed_turns = [_extract_turn_discourse_info(t["utterances"], lex) for t in turns]

        # 1. Exact Barzilay-Lapata Entity Grid across all dialogue entities
        dialogue_entities: set[str] = set()
        for pt in parsed_turns:
            dialogue_entities.update(pt["entities"].keys())

        for ent in dialogue_entities:
            for ti in range(len(parsed_turns) - 1):
                r1 = parsed_turns[ti]["entities"].get(ent, "-")
                r2 = parsed_turns[ti + 1]["entities"].get(ent, "-")
                transition_counts[f"{r1}->{r2}"] += 1

        # 2. Adjacent-turn TAACO overlap, Q&A adjacency, and clause-level pronoun echo
        for ti in range(len(parsed_turns) - 1):
            adjacent_pairs += 1
            pt1 = parsed_turns[ti]
            pt2 = parsed_turns[ti + 1]

            c1 = pt1["content_roots"]
            c2 = pt2["content_roots"]
            union = c1 | c2
            if union:
                jaccard_scores.append(len(c1 & c2) / len(union))

            has_ma_q = "ma" in pt1["particles"]
            if has_ma_q:
                qa_question_count += 1
                answered = any(p != "ma" for p in pt2["particles"]) if pt2["particles"] else False
                if answered:
                    qa_answered_count += 1

                sp1 = str(turns[ti].get("speaker", "")).strip().lower()
                sp2 = str(turns[ti + 1].get("speaker", "")).strip().lower()
                q_deictic_clauses = [
                    (preds, prons) for preds, prons in pt1["ma_clauses"] if prons
                ]
                if answered and sp1 != sp2 and q_deictic_clauses:
                    pronoun_echo_pairs += 1
                    echo_detected = False
                    for q_preds, q_prons in q_deictic_clauses:
                        for q_pron in q_prons:
                            inv_pron = _DEICTIC_INVERSE[q_pron]
                            same_pred_ans = [
                                a_prons
                                for a_preds, a_prons in pt2["ans_clauses"]
                                if a_preds & q_preds
                            ]
                            if not same_pred_ans:
                                continue
                            has_same_pron = any(q_pron in ap for ap in same_pred_ans)
                            has_inv_pron = any(inv_pron in ap for ap in same_pred_ans)
                            if has_same_pron and not has_inv_pron:
                                echo_detected = True
                                if len(pronoun_echo_examples) < 15:
                                    pronoun_echo_examples.append({
                                        "record": rec_idx,
                                        "turn": ti,
                                        "question": turns[ti]["text"],
                                        "answer": turns[ti + 1]["text"],
                                        "echoed_pronoun": q_pron,
                                    })
                                break
                        if echo_detected:
                            break
                    if echo_detected:
                        pronoun_echo_count += 1

    total_transitions = sum(transition_counts.values())
    if total_transitions > 0:
        entity_grid_transitions = {
            k: round(c / total_transitions, 6)
            for k, c in sorted(transition_counts.items())
        }
        continued = sum(
            c for k, c in transition_counts.items()
            if not k.startswith("-") and not k.endswith("-")
        )
        active_from = sum(
            c for k, c in transition_counts.items()
            if not k.startswith("-")
        )
        entity_grid_continuity = (continued / active_from) if active_from > 0 else 0.0
    else:
        entity_grid_transitions = {"-->-": 1.0}
        entity_grid_continuity = 0.0

    adj_turn_overlap_mean = (sum(jaccard_scores) / len(jaccard_scores)) if jaccard_scores else 0.0
    qa_adjacency_rate = (qa_answered_count / qa_question_count) if qa_question_count > 0 else 1.0
    pronoun_echo_rate = (pronoun_echo_count / pronoun_echo_pairs) if pronoun_echo_pairs > 0 else 0.0

    # Traffic-light verdict
    if multi_turn_records == 0:
        status = "WARN"
    elif (
        adj_turn_overlap_mean < 0.04
        or adj_turn_overlap_mean > 0.65
        or qa_adjacency_rate < 0.50
        or pronoun_echo_rate > 0.15
        or entity_grid_continuity < 0.05
    ):
        status = "FAIL"
    elif (
        adj_turn_overlap_mean < 0.08
        or adj_turn_overlap_mean > 0.55
        or qa_adjacency_rate < 0.80
        or pronoun_echo_rate > 0.05
        or entity_grid_continuity < 0.12
    ):
        status = "WARN"
    else:
        status = "PASS"

    return {
        "layer": "layer5_discourse_coherence",
        "status": status,
        "total_records": len(norm_records),
        "multi_turn_records": multi_turn_records,
        "adjacent_turn_pairs": adjacent_pairs,
        "entity_grid_continuity": round(entity_grid_continuity, 4),
        "entity_grid_transitions": entity_grid_transitions,
        "adj_turn_overlap_mean": round(adj_turn_overlap_mean, 4),
        "qa_question_count": qa_question_count,
        "qa_answered_count": qa_answered_count,
        "qa_adjacency_rate": round(qa_adjacency_rate, 4),
        "pronoun_echo_pairs": pronoun_echo_pairs,
        "pronoun_echo_count": pronoun_echo_count,
        "pronoun_echo_rate": round(pronoun_echo_rate, 4),
        "pronoun_echo_examples": pronoun_echo_examples,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Layer 5 - Talezo v1.0 Multi-Turn Discourse & Local Coherence Validator."
    )
    parser.add_argument("--input", required=True, help="Path to organic JSONL, chat JSONL, or plain-text file.")
    parser.add_argument("--dict", default=None, help="Optional path to Talezo v1.0 dictionary CSV.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_arg_parser().parse_args(argv)
    lex = validator.load_lexicon(args.dict) if args.dict else validator.load_lexicon()
    records = layer1_grammar.load_input_records(args.input)
    result = evaluate_layer5(records, lexicon=lex)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
