#!/usr/bin/env python3
"""Regenerate the parameter-and-threshold registry from the pipeline configuration.

Reads the shared Stage-02--13 YAML and the Stage-15 curation defaults, and prints
the registry as LaTeX rows so that the table in the manuscript cannot drift from
the code that produced the release.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path("/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets")
YAML_A = ROOT / "DMA_ship_trajectory_datasets/configs/dataset_v1.yaml"
YAML_B = ROOT / "track_b/configs/dataset_v1_track_b.yaml"
LEAVES = {
    "A": ["DMA_ship_trajectory_datasets", "NOAA_ship_trajectory_datasets",
          "Piraeus_ship_trajectory_datasets", "norway_ship_trajectory_datasets"],
    "B": ["track_b/DMA", "track_b/NOAA", "track_b/Piraeus", "track_b/Norway"],
}
LEAF_TAIL = "multi_type_mini_bench_build/standard_track_v1/summary.json"

RATIONALE = json.loads((Path(__file__).with_name("parameter_rationale.json")).read_text())


def flat_yaml(path: Path) -> dict:
    """Minimal reader for the flat `key: value` blocks these configs use."""
    out, section = {}, None
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(\S[\w_]*):\s*(.*)$", line)
        if m:
            section = m.group(1)
            if m.group(2).strip():
                out[section] = m.group(2).split("#")[0].strip()
            continue
        m = re.match(r"^\s+([\w_]+):\s*(.+)$", line)
        if m and section:
            out[f"{section}.{m.group(1)}"] = m.group(2).split("#")[0].strip()
    return out


def main() -> None:
    a, b = flat_yaml(YAML_A), flat_yaml(YAML_B)
    caps = {}
    for track, leaves in LEAVES.items():
        for leaf in leaves:
            cfg = json.loads((ROOT / leaf / LEAF_TAIL).read_text()).get("config", {})
            caps[f"{track}:{leaf.split('/')[-1]}"] = {
                k: cfg.get(k) for k in ("max_per_mmsi_train", "max_per_mmsi_eval",
                                        "max_per_segment_train", "max_per_segment_eval",
                                        "min_segment_step_gap_train")}
    values = {
        "hard_cap": a["thresholds.global_hard_speed_cap_knots"],
        "gap": a["thresholds.segmentation_gap_seconds"],
        "short_gap": a["thresholds.short_gap_max_seconds"],
        "grid": a["thresholds.resample_interval_seconds"],
        "minlen_a": a["thresholds.min_resampled_points"],
        "minlen_b": b["thresholds.min_resampled_points"],
        "stride_a": a["thresholds.sliding_window_step_points"],
        "stride_b": b["thresholds.sliding_window_step_points"],
        "span_a": int(a["thresholds.sliding_window_hist_points"]) + int(a["thresholds.sliding_window_fut_points"]),
        "span_b": int(b["thresholds.sliding_window_hist_points"]) + int(b["thresholds.sliding_window_fut_points"]),
        "soft_caps": {k.split(".")[-1]: v for k, v in a.items() if k.startswith("ship_type_caps.")},
        "stage15_caps": caps,
    }
    for key, val in values.items():
        rat = RATIONALE.get(key, "")
        print(f"{key} & {val} & {rat} \\\\")


if __name__ == "__main__":
    sys.exit(main())
