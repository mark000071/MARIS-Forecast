#!/usr/bin/env python3
"""Add unified ship_class_unified + ship_type_id_unified columns to existing
benchmark / standard_track / augmented CSVs.

For Norway, also folds in the VesselFinder enrichment so previously-unknown
vessels get proper class labels.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import pandas as pd

# Make taxonomy module importable
sys.path.insert(0, str(Path(__file__).parent))
from taxonomy import unify, unify_id, CLASS_TO_ID  # type: ignore


def load_enrichment(path: Path | None) -> dict[int, str]:
    if not path or not path.exists():
        return {}
    out = {}
    with path.open() as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln: continue
            try:
                rec = json.loads(ln)
            except Exception:
                continue
            if "_error" in rec or not rec.get("type"):
                continue
            m = rec.get("mmsi")
            if m is None: continue
            out[int(m)] = str(rec["type"])
    return out


def resolve_class(row, enrich: dict[int, str]) -> str:
    st = row.get("ship_type")
    cls = unify(st) if pd.notna(st) else "unknown"
    if cls != "unknown":
        return cls
    # try enrichment
    m = row.get("mmsi")
    if pd.notna(m) and int(m) in enrich:
        return unify(enrich[int(m)])
    return "unknown"


def patch_csv(path: Path, enrich: dict[int, str], dry_run: bool = False) -> dict:
    try:
        df = pd.read_csv(path, compression="gzip", low_memory=False)
    except Exception as e:
        return {"path": str(path), "error": str(e)}
    if "mmsi" not in df.columns:
        return {"path": str(path), "skipped": "no mmsi column"}
    # Choose ship_type source
    src_col = "ship_type" if "ship_type" in df.columns else None
    if src_col is None and "ship_class" in df.columns:
        df["ship_type"] = df["ship_class"]; src_col = "ship_type"
    if src_col is None:
        df["ship_type"] = None
    # Compute unified
    df["ship_class_unified"] = df.apply(lambda r: resolve_class(r, enrich), axis=1)
    df["ship_type_id_unified"] = df["ship_class_unified"].map(CLASS_TO_ID)
    n_total = len(df)
    n_known_before = int(df.get("ship_class", pd.Series([])).fillna("unknown").ne("unknown").sum()) if "ship_class" in df.columns else None
    n_known_after = int(df["ship_class_unified"].ne("unknown").sum())
    dist_after = df["ship_class_unified"].value_counts().to_dict()
    if not dry_run:
        df.to_csv(path, index=False, compression="gzip")
    return {
        "path": str(path),
        "rows": n_total,
        "known_before": n_known_before,
        "known_after": n_known_after,
        "dist_after": dist_after,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True, help="dataset root dir")
    p.add_argument("--enrichment", type=Path, default=None)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    enrich = load_enrichment(args.enrichment)
    print(f"[apply] enrichment: {len(enrich)} MMSIs from {args.enrichment}", flush=True)

    patterns = [
        "benchmark/**/*.csv.gz",
        "multi_type_mini_bench_build/standard_track_v1/{train,val,test}/*.csv.gz",
        "multi_type_mini_bench_build/standard_track_v1/context_v1/augmented/{train,val,test}/*.csv.gz",
        "multi_type_mini_bench_build/standard_track_v1/context_v1/social/features/{train,val,test}/social_features.csv",
    ]
    files = set()
    for pat in patterns:
        # Manually expand {a,b,c} braces via Python
        parts = [pat]
        while any("{" in s for s in parts):
            new_parts = []
            for s in parts:
                i = s.find("{")
                if i < 0: new_parts.append(s); continue
                j = s.find("}", i)
                if j < 0: new_parts.append(s); continue
                opts = s[i+1:j].split(",")
                for opt in opts:
                    new_parts.append(s[:i] + opt + s[j+1:])
            parts = new_parts
        for fp in parts:
            files.update(glob.glob(str(args.root / fp), recursive=True))
    files = sorted(files)
    print(f"[apply] {len(files)} CSV files to patch", flush=True)

    summary = {"files_patched": [], "totals": {"rows": 0}}
    for f in files:
        result = patch_csv(Path(f), enrich, dry_run=args.dry_run)
        print(f"  {Path(f).relative_to(args.root)}: {result.get('rows','-')} rows  "
              f"known {result.get('known_before')}->{result.get('known_after')}  "
              f"dist={result.get('dist_after',{})}", flush=True)
        summary["files_patched"].append(result)
        summary["totals"]["rows"] += result.get("rows", 0)
    (args.root / "_unified_taxonomy_apply_summary.json").write_text(
        json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
