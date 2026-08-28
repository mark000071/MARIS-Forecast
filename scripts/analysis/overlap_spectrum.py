#!/usr/bin/env python3
"""Per-window maximum temporal overlap with any other released window of the same segment."""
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
SPAN = {"A": 60, "B": 270}
out = {}
for (track, feed), p in LEAVES.items():
    df = pd.concat([pd.read_csv(ROOT / p / "reports" / f"{sp}_selected_metadata.csv",
                                usecols=["segment_id", "sample_step"])
                    for sp in ("train", "val", "test")])
    span = SPAN[track]
    vals = []
    for _, g in df.groupby("segment_id"):
        s = np.sort(g.sample_step.values.astype(float))
        for i in range(s.size):
            d = np.abs(s - s[i])
            d = d[np.arange(s.size) != i]
            vals.append(0.0 if d.size == 0 else float(np.clip(span - d.min(), 0, None) / span))
    v = np.asarray(vals)
    out[f"{track}|{feed}"] = dict(
        n=int(v.size), mean=float(v.mean()), median=float(np.median(v)),
        frac_zero=float((v == 0).mean()), frac_ge_50=float((v >= 0.5).mean()),
        frac_ge_90=float((v >= 0.9).mean()),
        hist=np.histogram(v, bins=np.linspace(0, 1, 21))[0].tolist())
    print(track, feed, {k: val for k, val in out[f"{track}|{feed}"].items() if k != "hist"})
Path("analysis/out").mkdir(parents=True, exist_ok=True)
json.dump(out, open("analysis/out/overlap_spectrum.json", "w"))
