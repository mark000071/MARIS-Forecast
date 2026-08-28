#!/usr/bin/env python3
"""Feed-level aggregation of the sampling-frame accounting (Table 4 of the paper)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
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


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = x.size
    if n == 0 or x.sum() == 0:
        return float("nan")
    return float((2 * (np.arange(1, n + 1) * x).sum()) / (n * x.sum()) - (n + 1) / n)


rows, lor = [], {}
for (track, feed), p in LEAVES.items():
    cfg = json.loads((ROOT / p / "summary.json").read_text()).get("config", {})
    dfs = []
    for sp in ("train", "val", "test"):
        d = pd.read_csv(ROOT / p / "reports" / f"{sp}_selected_metadata.csv",
                        usecols=["mmsi", "segment_id", "sample_step", "difficulty_tier"])
        d["split"] = sp
        d["cap_m"] = cfg.get(f"max_per_mmsi_{'train' if sp == 'train' else 'eval'}")
        d["cap_s"] = cfg.get(f"max_per_segment_{'train' if sp == 'train' else 'eval'}")
        dfs.append(d)
    df = pd.concat(dfs, ignore_index=True)

    pv = df.groupby(["split", "mmsi"]).size().rename("n").reset_index()
    pv = pv.merge(df.groupby("split")["cap_m"].first(), on="split")
    ps = df.groupby(["split", "segment_id"]).size().rename("n").reset_index()
    ps = ps.merge(df.groupby("split")["cap_s"].first(), on="split")

    # overlap: fraction of released windows with any same-segment partner closer than the span
    span = SPAN[track]
    iso = 0
    maxov = []
    for _, g in df.groupby("segment_id"):
        s = np.sort(g.sample_step.values.astype(float))
        for i in range(s.size):
            d_ = np.abs(s - s[i])
            d_ = d_[np.arange(s.size) != i]
            m = 0.0 if d_.size == 0 else float(np.clip(span - d_, 0, None).max() / span)
            maxov.append(m)
            iso += (m <= 0)

    rows.append(dict(
        track=track, feed=feed, windows=len(df),
        n_mmsi=pv.mmsi.nunique(), n_segments=ps.segment_id.nunique(),
        wpv_median=float(pv.n.median()), wpv_q1=float(pv.n.quantile(.25)),
        wpv_q3=float(pv.n.quantile(.75)), wpv_max=int(pv.n.max()),
        gini_vessel=gini(pv.n.values),
        wps_median=float(ps.n.median()), wps_q1=float(ps.n.quantile(.25)),
        wps_q3=float(ps.n.quantile(.75)), wps_max=int(ps.n.max()),
        gini_segment=gini(ps.n.values),
        cap_mmsi_train=cfg.get("max_per_mmsi_train"), cap_mmsi_eval=cfg.get("max_per_mmsi_eval"),
        cap_seg_train=cfg.get("max_per_segment_train"), cap_seg_eval=cfg.get("max_per_segment_eval"),
        frac_vessels_at_cap=float((pv.n >= pv.cap_m).mean()),
        frac_windows_from_capped_vessels=float(pv.n[pv.n >= pv.cap_m].sum() / len(df)),
        frac_segments_at_cap=float((ps.n >= ps.cap_s).mean()),
        frac_windows_from_capped_segments=float(ps.n[ps.n >= ps.cap_s].sum() / len(df)),
        frac_windows_isolated=iso / len(df),
        mean_max_overlap=float(np.mean(maxov)),
        top10pct_vessel_share=float(np.sort(pv.n.values)[-max(1, pv.shape[0] // 10):].sum() / len(df)),
    ))
    lor[f"{track}|{feed}"] = dict(vessel=pv.n.tolist(), segment=ps.n.tolist())
    print(rows[-1])

out = HERE / "out"
out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "sampling_frame_by_feed.csv", index=False)
json.dump(lor, open(out / "lorenz_by_feed.json", "w"))
