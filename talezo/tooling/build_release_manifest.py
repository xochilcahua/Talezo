#!/usr/bin/env python3
"""Build or verify MANIFEST.json for the official Talezo v1.0 repository.

Pure Python 3 standard library only. Computes SHA-256 checksums, byte sizes,
and exact row/record/utterance counts for all canonical deliverables across:
  - Root docs (README.md, CONTEXT.md, AGENTS.md, GLOSSARY.md)
  - language/
  - datasets/
  - evaluation/
  - tooling/ (including self_tests/ and inputs/)
  - research/
  - history/ (including adr/ and archive/)

CLI:
  python3 tooling/build_release_manifest.py [--repo-root .] [--out MANIFEST.json] [--check]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT_DEFAULT = Path(__file__).resolve().parent.parent

CANONICAL_DIRS: tuple[str, ...] = (
    "language",
    "datasets",
    "evaluation",
    "tooling",
    "research",
    "history",
)

ROOT_DOCS: tuple[str, ...] = (
    "README.md",
    "CONTEXT.md",
    "AGENTS.md",
    "GLOSSARY.md",
)

IGNORED_NAMES: frozenset[str] = frozenset({
    ".DS_Store",
    "__pycache__",
    "MANIFEST.json",
})


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def count_utterances_in_records(records: list[dict[str, Any]]) -> int:
    """Count Talezo utterances using layer1_grammar.normalize_records (matches gold_baseline)."""
    vdir = str(REPO_ROOT_DEFAULT / "evaluation")
    if vdir not in sys.path:
        sys.path.insert(0, vdir)
    import layer1_grammar  # type: ignore[import-not-found]
    norm = layer1_grammar.normalize_records(records)
    return sum(len(t.get("utterances", [])) for r in norm for t in r.get("turns", []))


def inspect_file_metrics(rel_path: str, abs_path: Path) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "path": rel_path,
        "bytes": abs_path.stat().st_size,
        "sha256": sha256_file(abs_path),
    }

    suffix = abs_path.suffix.lower()
    if suffix == ".jsonl":
        row_count = 0
        turn_count = 0
        organic_records: list[dict[str, Any]] = []
        is_organic = rel_path == "datasets/train_organic_curated.jsonl"
        with abs_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row_count += 1
                if is_organic:
                    rec = json.loads(line)
                    organic_records.append(rec)
                    turn_count += len(rec.get("turns", []))
        entry["rows"] = row_count
        if is_organic:
            entry["turns"] = turn_count
            entry["utterances"] = count_utterances_in_records(organic_records)
    elif suffix == ".csv":
        with abs_path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader, None)
            rows = sum(1 for row in reader if any(cell.strip() for cell in row))
        entry["rows"] = rows
        if header is not None:
            entry["columns"] = len(header)
    return entry


def collect_canonical_files(repo_root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ROOT_DOCS:
        p = repo_root / name
        if p.is_file():
            files.append(p)
    for dname in CANONICAL_DIRS:
        dpath = repo_root / dname
        if not dpath.is_dir():
            continue
        for p in sorted(dpath.rglob("*")):
            if not p.is_file():
                continue
            if any(part in IGNORED_NAMES or part.startswith(".") for part in p.relative_to(repo_root).parts):
                continue
            if p.suffix in {".pyc", ".pyo"}:
                continue
            files.append(p)
    return sorted(files, key=lambda p: p.relative_to(repo_root).as_posix())


def build_manifest(repo_root: Path) -> dict[str, Any]:
    files = collect_canonical_files(repo_root)
    entries: list[dict[str, Any]] = []
    totals_by_dir: dict[str, dict[str, int]] = {}
    dataset_summary: dict[str, Any] = {}
    lexicon_summary: dict[str, Any] = {}

    total_bytes = 0
    for fpath in files:
        rel = fpath.relative_to(repo_root).as_posix()
        info = inspect_file_metrics(rel, fpath)
        entries.append(info)
        total_bytes += info["bytes"]

        top = rel.split("/", 1)[0] if "/" in rel else "_root"
        bucket = totals_by_dir.setdefault(top, {"files": 0, "bytes": 0})
        bucket["files"] += 1
        bucket["bytes"] += info["bytes"]

        if rel.startswith("datasets/") and rel.endswith(".jsonl"):
            ds_entry: dict[str, Any] = {"rows": info["rows"], "bytes": info["bytes"]}
            if "turns" in info:
                ds_entry["turns"] = info["turns"]
            if "utterances" in info:
                ds_entry["utterances"] = info["utterances"]
            dataset_summary[rel] = ds_entry
        elif rel.startswith("language/") and rel.endswith(".csv"):
            lexicon_summary[rel] = {
                "rows": info["rows"],
                "columns": info.get("columns", 0),
                "bytes": info["bytes"],
            }

    return {
        "schema_version": "talezo_v1_0_release_manifest",
        "language": "Talezo",
        "version": "1.0",
        "file_count": len(entries),
        "total_bytes": total_bytes,
        "summary": {
            "lexicon": lexicon_summary,
            "datasets": dataset_summary,
            "directories": totals_by_dir,
        },
        "files": entries,
    }


def verify_manifest(repo_root: Path, manifest_path: Path) -> int:
    if not manifest_path.is_file():
        print(f"[FAIL] Missing manifest: {manifest_path}", file=sys.stderr)
        return 1
    recorded = json.loads(manifest_path.read_text(encoding="utf-8"))
    fresh = build_manifest(repo_root)

    rec_map = {e["path"]: e for e in recorded.get("files", [])}
    fresh_map = {e["path"]: e for e in fresh.get("files", [])}

    missing = sorted(set(rec_map) - set(fresh_map))
    extra = sorted(set(fresh_map) - set(rec_map))
    mismatched: list[str] = []
    for k in sorted(set(rec_map) & set(fresh_map)):
        if rec_map[k] != fresh_map[k]:
            mismatched.append(k)

    if missing or extra or mismatched:
        if missing:
            print(f"[FAIL] Missing files ({len(missing)}): {missing}", file=sys.stderr)
        if extra:
            print(f"[FAIL] Unlisted files ({len(extra)}): {extra}", file=sys.stderr)
        if mismatched:
            print(f"[FAIL] Checksum/metric mismatch ({len(mismatched)}): {mismatched}", file=sys.stderr)
        return 1

    print(
        f"[PASS] MANIFEST.json verified: {len(fresh_map)}/{len(fresh_map)} files match "
        f"({fresh['total_bytes']:,} bytes)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or verify Talezo v1.0 MANIFEST.json.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT_DEFAULT, help="Repository root directory")
    parser.add_argument("--out", type=Path, default=None, help="Output manifest path (default: <repo-root>/MANIFEST.json)")
    parser.add_argument("--check", action="store_true", help="Verify existing MANIFEST.json without rewriting")
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    out_path = (args.out if args.out is not None else repo_root / "MANIFEST.json").resolve()

    if args.check:
        return verify_manifest(repo_root, out_path)

    manifest = build_manifest(repo_root)
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[OK] Wrote {out_path} ({manifest['file_count']} files, "
        f"{manifest['total_bytes']:,} bytes)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
