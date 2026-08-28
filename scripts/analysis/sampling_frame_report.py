#!/usr/bin/env python3
"""Sampling-frame accounting for MARIS-Forecast.

Reports, for every (feed x track x split) cell of the released benchmark:
  * unique MMSIs, unique continuous segments, released windows
  * windows-per-vessel and windows-per-segment distribution (median, IQR, max)
  * Gini coefficient of the per-vessel and per-segment contribution
  * realised binding rate of the Stage-15 per-MMSI and per-segment caps
  * temporal overlap between released windows drawn from the same segment
  * construction-funnel counts (candidate -> eligible -> curated)

All inputs are files of the public release; nothing is recomputed from raw AIS.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets")

LEAVES = {
    ("A", "Denmark"): ROOT / "DMA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "United States"): ROOT / "NOAA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "Greece"): ROOT / "Piraeus_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "Norway"): ROOT / "norway_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Denmark"): ROOT / "track_b/DMA/multi_type_mini_bench_build/standard_track_v1",
    ("B", "United States"): ROOT / "track_b/NOAA/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Greece"): ROOT / "track_b/Piraeus/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Norway"): ROOT / "track_b/Norway/multi_type_mini_bench_build/standard_track_v1",
}

SPAN_POINTS = {"A": 60, "B": 270}      # hist + fut
STRIDE_POINTS = {"A": 5, "B": 30}      # Stage-11 sliding-window stride
DT = 20.0                              # seconds per point


def gini(x: np.ndarray) -> float:
    """Gini coefficient of a non-negative contribution vector."""
    x = np.sort(np.asarray(x, dtype=float))
    n = x.size
    if n == 0 or x.sum() == 0:
        return float("nan")
    idx = np.arange(1, n + 1)
    return float((2.0 * (idx * x).sum()) / (n * x.sum()) - (n + 1.0) / n)


def lorenz(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x = np.sort(np.asarray(x, dtype=float))
    cum = np.cumsum(x)
    return (np.arange(1, x.size + 1) / x.size,
            cum / cum[-1] if cum[-1] > 0 else cum)


def overlap_stats(steps_by_segment, span_points: int):
    """Pairwise temporal-overlap statistics among released windows of one split.

    `steps_by_segment` maps segment_id -> array of window start indices (in points).
    Returns (fraction of windows with no overlapping partner, median overlap
    fraction over overlapping pairs, mean max-overlap per window).
    """
    n_windows = 0
    n_isolated = 0
    overlaps = []
    max_ov_per_window = []
    for steps in steps_by_segment:
        s = np.sort(np.asarray(steps, dtype=float))
        n_windows += s.size
        if s.size == 1:
            n_isolated += 1
            max_ov_per_window.append(0.0)
            continue
        # pairwise |delta| within the span; only neighbours closer than the span overlap
        for i in range(s.size):
            d = np.abs(s - s[i])
            d = d[np.arange(s.size) != i]
            ov = np.clip(span_points - d, 0, None) / span_points
            if ov.max() <= 0:
                n_isolated += 1
            max_ov_per_window.append(float(ov.max()))
            # count each unordered pair once
            if i + 1 < s.size:
                dd = s[i + 1:] - s[i]
                o = np.clip(span_points - dd, 0, None) / span_points
                overlaps.extend(o[o > 0].tolist())
    overlaps = np.asarray(overlaps) if overlaps else np.asarray([])
    return dict(
        n_windows=n_windows,
        frac_isolated=n_isolated / max(n_windows, 1),
        median_pair_overlap=float(np.median(overlaps)) if overlaps.size else float("nan"),
        mean_max_overlap=float(np.mean(max_ov_per_window)) if max_ov_per_window else float("nan"),
        n_overlapping_pairs=int(overlaps.size),
    )


def summarise(v: np.ndarray) -> dict:
    return dict(
        median=float(np.median(v)),
        q1=float(np.percentile(v, 25)),
        q3=float(np.percentile(v, 75)),
        mean=float(np.mean(v)),
        max=int(np.max(v)),
        gini=gini(v),
    )


def main() -> None:
    rows = []
    funnel = []
    lorenz_data = {}
    for (track, feed), leaf in LEAVES.items():
        summary = json.loads((leaf / "summary.json").read_text())
        cfg = summary.get("config", {})
        span = SPAN_POINTS[track]
        for split in ("train", "val", "test"):
            meta_path = leaf / "reports" / f"{split}_selected_metadata.csv"
            df = pd.read_csv(meta_path, usecols=["sample_id", "mmsi", "segment_id",
                                                 "sample_step", "difficulty_tier"])
            per_vessel = df.groupby("mmsi").size().values
            per_segment = df.groupby("segment_id").size().values
            cap_mmsi = cfg.get(f"max_per_mmsi_{'train' if split == 'train' else 'eval'}")
            cap_seg = cfg.get(f"max_per_segment_{'train' if split == 'train' else 'eval'}")
            n_v_bind = int((per_vessel >= cap_mmsi).sum()) if cap_mmsi else 0
            w_v_bind = int(per_vessel[per_vessel >= cap_mmsi].sum()) if cap_mmsi else 0
            n_s_bind = int((per_segment >= cap_seg).sum()) if cap_seg else 0
            w_s_bind = int(per_segment[per_segment >= cap_seg].sum()) if cap_seg else 0

            ov = overlap_stats([g.values for _, g in df.groupby("segment_id")["sample_step"]], span)

            sv, ss = summarise(per_vessel), summarise(per_segment)
            rows.append(dict(
                track=track, feed=feed, split=split,
                windows=len(df), n_mmsi=len(per_vessel), n_segments=len(per_segment),
                win_per_vessel_median=sv["median"], win_per_vessel_q1=sv["q1"],
                win_per_vessel_q3=sv["q3"], win_per_vessel_max=sv["max"],
                win_per_vessel_mean=sv["mean"], gini_vessel=sv["gini"],
                win_per_segment_median=ss["median"], win_per_segment_q1=ss["q1"],
                win_per_segment_q3=ss["q3"], win_per_segment_max=ss["max"],
                win_per_segment_mean=ss["mean"], gini_segment=ss["gini"],
                cap_mmsi=cap_mmsi, vessels_at_cap=n_v_bind,
                frac_vessels_at_cap=n_v_bind / len(per_vessel),
                frac_windows_from_capped_vessels=w_v_bind / len(df),
                cap_segment=cap_seg, segments_at_cap=n_s_bind,
                frac_segments_at_cap=n_s_bind / len(per_segment),
                frac_windows_from_capped_segments=w_s_bind / len(df),
                frac_windows_isolated=ov["frac_isolated"],
                median_pair_overlap=ov["median_pair_overlap"],
                mean_max_overlap=ov["mean_max_overlap"],
                difficulty_easy=int((df.difficulty_tier == "easy").sum()),
                difficulty_medium=int((df.difficulty_tier == "medium").sum()),
                difficulty_hard=int((df.difficulty_tier == "hard").sum()),
            ))
            lorenz_data[(track, feed, split)] = dict(vessel=per_vessel.tolist(),
                                                     segment=per_segment.tolist())
            sp = summary.get(split, {})
            funnel.append(dict(track=track, feed=feed, split=split,
                               candidate_windows=sp.get("input_rows"),
                               eligible_windows=sp.get("eligible_candidates"),
                               curated_windows=sp.get("selected"),
                               unique_mmsi=sp.get("unique_mmsi"),
                               unique_segments=sp.get("unique_segments")))

    out = Path(__file__).resolve().parent / "out"
    out.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "sampling_frame_by_split.csv", index=False)
    pd.DataFrame(funnel).to_csv(out / "construction_funnel.csv", index=False)
    with open(out / "lorenz_data.json", "w") as f:
        json.dump({f"{k[0]}|{k[1]}|{k[2]}": v for k, v in lorenz_data.items()}, f)
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
