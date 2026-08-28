#!/usr/bin/env python3
"""MMSI-level cluster bootstrap for released evaluation cells.

Windows from the same vessel are not independent, so an interval built by
resampling windows understates uncertainty.  This resamples whole vessels.
Applied here to the constant-velocity displacement errors of every test split
to show how much wider the interval becomes on the small Track B cohorts.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets")
LEAVES = {
    ("A", "Denmark"): "DMA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "United States"): "NOAA_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "Greece"): "Piraeus_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("A", "Norway"): "norway_ship_trajectory_datasets/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Denmark"): "track_b/DMA/multi_type_mini_bench_build/standard_track_v1",
    ("B", "United States"): "track_b/NOAA/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Greece"): "track_b/Piraeus/multi_type_mini_bench_build/standard_track_v1",
    ("B", "Norway"): "track_b/Norway/multi_type_mini_bench_build/standard_track_v1",
}
B = 2000
RNG = np.random.default_rng(0)


def cv_error(row) -> float:
    hx = np.asarray(json.loads(row.hist_x_json), float)
    hy = np.asarray(json.loads(row.hist_y_json), float)
    fx = np.asarray(json.loads(row.fut_x_json), float)
    fy = np.asarray(json.loads(row.fut_y_json), float)
    vx, vy = hx[-1] - hx[-2], hy[-1] - hy[-2]
    k = np.arange(1, fx.size + 1)
    return float(np.mean(np.hypot(hx[-1] + vx * k - fx, hy[-1] + vy * k - fy)))


def boot(err, groups, stat):
    keys = np.unique(groups)
    idx_by_key = {k: np.flatnonzero(groups == k) for k in keys}
    vals = np.empty(B)
    for b in range(B):
        pick = RNG.choice(keys, size=keys.size, replace=True)
        vals[b] = stat(np.concatenate([idx_by_key[k] for k in pick]))
    return np.percentile(vals, [2.5, 97.5])


def main() -> None:
    rows = []
    for (track, feed), leaf in LEAVES.items():
        df = pd.read_csv(ROOT / leaf / "test" / "part-000.csv.gz",
                         usecols=["mmsi", "hist_x_json", "hist_y_json",
                                  "fut_x_json", "fut_y_json"], low_memory=False)
        err = np.array([cv_error(r) for r in df.itertuples()])
        g = df.mmsi.values
        lo_m, hi_m = boot(err, g, lambda i: err[i].mean())
        lo_d, hi_d = boot(err, g, lambda i: np.median(err[i]))
        # window-level (naive) interval for comparison
        n = err.size
        naive = np.percentile([err[RNG.integers(0, n, n)].mean() for _ in range(B)], [2.5, 97.5])
        rec = dict(track=track, feed=feed, n=n, n_mmsi=int(np.unique(g).size),
                   mean=err.mean(), mean_ci_lo=lo_m, mean_ci_hi=hi_m,
                   mean_ci_relwidth=(hi_m - lo_m) / err.mean(),
                   naive_ci_relwidth=(naive[1] - naive[0]) / err.mean(),
                   median=float(np.median(err)), median_ci_lo=lo_d, median_ci_hi=hi_d,
                   median_ci_relwidth=(hi_d - lo_d) / np.median(err))
        rows.append(rec)
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec.items()})
    d = Path(__file__).resolve().parent / "out"
    d.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(d / "cluster_bootstrap.csv", index=False)


if __name__ == "__main__":
    main()
