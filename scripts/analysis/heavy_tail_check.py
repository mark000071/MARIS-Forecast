#!/usr/bin/env python3
"""Heavy-tail diagnostic for the released test cells.

Runs a constant-velocity dead-reckoning predictor (no training, no fitting) on
every test split and reports the mean, median and mean/median ratio of the
per-sample displacement error.  The point of the statistic is not the accuracy
of the predictor but the shape of the error distribution: a mean far above the
median is what makes a small cohort's mean unstable.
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
DT = 20.0


def ade_constant_velocity(row) -> float:
    hx = np.asarray(json.loads(row.hist_x_json), float)
    hy = np.asarray(json.loads(row.hist_y_json), float)
    fx = np.asarray(json.loads(row.fut_x_json), float)
    fy = np.asarray(json.loads(row.fut_y_json), float)
    vx, vy = hx[-1] - hx[-2], hy[-1] - hy[-2]      # last observed step, per 20 s
    k = np.arange(1, fx.size + 1)
    px, py = hx[-1] + vx * k, hy[-1] + vy * k
    return float(np.mean(np.hypot(px - fx, py - fy)))


def main() -> None:
    out = []
    for (track, feed), leaf in LEAVES.items():
        df = pd.read_csv(ROOT / leaf / "test" / "part-000.csv.gz",
                         usecols=["sample_id", "mmsi", "hist_x_json", "hist_y_json",
                                  "fut_x_json", "fut_y_json"], low_memory=False)
        err = np.array([ade_constant_velocity(r) for r in df.itertuples()])
        rec = dict(track=track, feed=feed, n=int(err.size),
                   mean=float(err.mean()), median=float(np.median(err)),
                   ratio=float(err.mean() / np.median(err)),
                   p90=float(np.percentile(err, 90)), p99=float(np.percentile(err, 99)),
                   max=float(err.max()),
                   top1pct_share=float(np.sort(err)[-max(1, err.size // 100):].sum() / err.sum()))
        out.append(rec)
        print(rec)
    d = Path(__file__).resolve().parent / "out"
    d.mkdir(exist_ok=True)
    pd.DataFrame(out).to_csv(d / "heavy_tail.csv", index=False)


if __name__ == "__main__":
    main()
