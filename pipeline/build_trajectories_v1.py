#!/usr/bin/env python3
"""Build the trajectory-level release product `trajectories_v1/`.

For every region this exports

  segments/<split>/segments.csv.gz   cleaned, 20-s-resampled continuous segments
                                     that contribute at least one released window
  window_to_segment_map.csv.gz       one row per released window (both tracks),
                                     locating it inside its parent segment
  segment_index.csv                  one row per segment: duration, point count,
                                     interpolated share, bbox, windows contributed

The segments are the Stage-10 output, i.e. the substrate from which both tracks
were windowed; Track A and Track B share this pool, so it is stored once per
region rather than once per track leaf.
"""
from __future__ import annotations

import glob
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets")
OUT = Path("/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets/trajectories_v1")

REGIONS = {
    "dma": dict(interim="DMA_ship_trajectory_datasets",
                a="DMA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
                b="track_b/DMA/multi_type_mini_bench_build/standard_track_v1"),
    "noaa": dict(interim="NOAA_ship_trajectory_datasets",
                 a="NOAA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
                 b="track_b/NOAA/multi_type_mini_bench_build/standard_track_v1"),
    "piraeus": dict(interim="Piraeus_ship_trajectory_datasets",
                    a="Piraeus_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
                    b="track_b/Piraeus/multi_type_mini_bench_build/standard_track_v1"),
    "norway": dict(interim="norway_ship_trajectory_datasets",
                   a="norway_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
                   b="track_b/Norway/multi_type_mini_bench_build/standard_track_v1"),
}
SPAN = {"A": 60, "B": 270}
HIST = {"A": 30, "B": 90}
KEEP = ["segment_id", "mmsi", "timestamp_utc", "lat", "lon", "sog", "cog", "heading",
        "ship_class", "ship_type", "is_gap_imputed_point", "is_grid_interpolated_point"]


def split_of(mmsi: int) -> str:
    b = int(hashlib.md5(str(int(mmsi)).encode()).hexdigest(), 16) % 10
    return {0: "val", 1: "test"}.get(b, "train")


def released_windows(leaf: Path, track: str) -> pd.DataFrame:
    frames = []
    for sp in ("train", "val", "test"):
        d = pd.read_csv(leaf / "reports" / f"{sp}_selected_metadata.csv",
                        usecols=["sample_id", "mmsi", "segment_id", "sample_step",
                                 "difficulty_tier", "difficulty_score", "quality_score"])
        d["split"] = sp
        frames.append(d)
    out = pd.concat(frames, ignore_index=True)
    out["track"] = track
    return out


def main(region: str) -> None:
    cfg = REGIONS[region]
    wa = released_windows(ROOT / cfg["a"], "A")
    wb = released_windows(ROOT / cfg["b"], "B")
    wins = pd.concat([wa, wb], ignore_index=True)
    wanted = set(wins.segment_id)
    print(f"[{region}] released windows: A={len(wa):,} B={len(wb):,}  "
          f"distinct parent segments={len(wanted):,}", flush=True)

    parts = sorted(glob.glob(str(ROOT / cfg["interim"] /
                                 "data_interim/10_minlen_filtered/partitions/*.csv.gz")))
    dest = OUT / region
    (dest / "segments").mkdir(parents=True, exist_ok=True)
    writers = {sp: (dest / "segments" / sp) for sp in ("train", "val", "test")}
    for p in writers.values():
        p.mkdir(parents=True, exist_ok=True)
    buffers = {sp: [] for sp in writers}
    index_rows = []
    seen = set()

    for i, p in enumerate(parts):
        df = pd.read_csv(p, usecols=lambda c: c in KEEP, low_memory=False)
        df = df[df.segment_id.isin(wanted)]
        if df.empty:
            continue
        for seg, g in df.groupby("segment_id", sort=False):
            g = g.sort_values("timestamp_utc")
            mmsi = int(g.mmsi.iloc[0])
            sp = split_of(mmsi)
            t = pd.to_datetime(g.timestamp_utc, utc=True)
            gi = g.get("is_gap_imputed_point", pd.Series(False, index=g.index)).fillna(False)
            gr = g.get("is_grid_interpolated_point", pd.Series(False, index=g.index)).fillna(False)
            out = pd.DataFrame(dict(
                segment_id=seg, mmsi=mmsi, point_index=np.arange(len(g)),
                t=t.dt.strftime("%Y-%m-%dT%H:%M:%S+00:00").values,
                lat=g.lat.round(7).values, lon=g.lon.round(7).values,
                sog=g.sog.values, cog=g.cog.values,
                heading=g.heading.values if "heading" in g else np.nan,
                ship_class=g.ship_class.iloc[-1] if "ship_class" in g else None,
                is_gap_imputed=gi.astype(bool).values,
                is_grid_interpolated=gr.astype(bool).values,
                split=sp, source=region))
            buffers[sp].append(out)
            seen.add(seg)
            index_rows.append(dict(
                segment_id=seg, mmsi=mmsi, split=sp, source=region,
                n_points=len(g),
                duration_s=float((t.iloc[-1] - t.iloc[0]).total_seconds()),
                t_start=out.t.iloc[0], t_end=out.t.iloc[-1],
                lat_min=float(g.lat.min()), lat_max=float(g.lat.max()),
                lon_min=float(g.lon.min()), lon_max=float(g.lon.max()),
                gap_imputed_fraction=float(gi.mean()),
                grid_interpolated_fraction=float(gr.mean()),
                ship_class=out.ship_class.iloc[0]))
        print(f"  [{region}] part {i+1}/{len(parts)}  segments so far {len(seen):,}", flush=True)

    for sp, buf in buffers.items():
        if not buf:
            continue
        pd.concat(buf, ignore_index=True).to_csv(
            writers[sp] / "segments.csv.gz", index=False, compression="gzip")
    idx = pd.DataFrame(index_rows)

    # window -> segment mapping
    npts = idx.set_index("segment_id").n_points.to_dict()
    tstart = idx.set_index("segment_id").t_start.to_dict()
    wins = wins[wins.segment_id.isin(npts)].copy()
    wins["segment_n_points"] = wins.segment_id.map(npts)
    wins["hist_start_index"] = wins.sample_step
    wins["anchor_index"] = wins.sample_step + wins.track.map(HIST) - 1
    wins["pred_end_index"] = wins.sample_step + wins.track.map(SPAN) - 1
    wins["position_in_segment"] = wins.anchor_index / (wins.segment_n_points - 1)
    both = set(wa.segment_id) & set(wb.segment_id)
    wins["both_tracks"] = wins.segment_id.isin(both)
    wins["segment_t_start"] = wins.segment_id.map(tstart)
    cols = ["sample_id", "track", "split", "mmsi", "segment_id", "segment_n_points",
            "hist_start_index", "anchor_index", "pred_end_index", "position_in_segment",
            "both_tracks", "segment_t_start", "difficulty_tier", "difficulty_score",
            "quality_score"]
    wins[cols].to_csv(dest / "window_to_segment_map.csv.gz", index=False, compression="gzip")

    cnt = wins.groupby(["segment_id", "track"]).size().unstack(fill_value=0)
    idx = idx.merge(cnt.rename(columns={"A": "n_track_a_windows", "B": "n_track_b_windows"}),
                    left_on="segment_id", right_index=True, how="left").fillna(
        {"n_track_a_windows": 0, "n_track_b_windows": 0})
    idx["both_tracks"] = (idx.n_track_a_windows > 0) & (idx.n_track_b_windows > 0)
    idx.to_csv(dest / "segment_index.csv", index=False)

    json.dump(dict(region=region, n_segments=int(len(idx)),
                   n_windows_track_a=int((wins.track == "A").sum()),
                   n_windows_track_b=int((wins.track == "B").sum()),
                   n_segments_both_tracks=int(idx.both_tracks.sum()),
                   total_points=int(idx.n_points.sum()),
                   median_duration_min=float(idx.duration_s.median() / 60)),
              open(dest / "summary.json", "w"), indent=1)
    print(f"[{region}] DONE  segments={len(idx):,} points={idx.n_points.sum():,}", flush=True)


if __name__ == "__main__":
    for r in (sys.argv[1:] or list(REGIONS)):
        main(r)
