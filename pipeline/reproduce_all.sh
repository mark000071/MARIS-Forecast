#!/usr/bin/env bash
# Single-command reproduction of the cross-domain extension:
# downloads Piraeus + Norway, preprocesses, runs the 13-stage pipeline on each,
# and renders sample-trajectory visualisations.
#
# Assumes:
#   - bash, curl, python3 (>=3.9), pandas, matplotlib, numpy installed
#   - ~20 GB free disk
#   - Network access to zenodo.org and kystdatahuset.no
#
# Usage:
#   bash scripts/reproduce_all.sh [PYTHON_BIN] [JOBS]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${1:-/mnt/nfs/kun/conda_envs/deepjscc/bin/python}"
JOBS="${2:-8}"

echo "============================================================"
echo "  Cross-domain dataset extension: Piraeus + Norway"
echo "  python=$PYTHON_BIN  jobs=$JOBS"
echo "============================================================"

# -------------------- Piraeus --------------------
PIR="${ROOT}/Piraeus_ship_trajectory_datasets"
mkdir -p "${PIR}/data_raw/2019-12" "${PIR}/logs"
echo "[piraeus] (1/4) download from Zenodo if missing..."
for f in noaa_weather.zip geodata.zip ais_static.zip unipi_ais_dynamic_2019.zip unipi_ais_dynamic_synopses.zip; do
  if [ ! -f "${PIR}/data_raw/${f}" ]; then
    curl -L --fail --retry 3 -C - -o "${PIR}/data_raw/${f}" \
      "https://zenodo.org/api/records/6323416/files/${f}/content"
  fi
done
echo "[piraeus] (2/4) extract December 2019 + static + geodata..."
"${PYTHON_BIN}" - <<PY
import zipfile, shutil, os
os.chdir("${PIR}/data_raw")
os.makedirs("2019-12", exist_ok=True)
if not os.path.exists("2019-12/unipi_ais_dynamic_dec2019.csv"):
    with zipfile.ZipFile("unipi_ais_dynamic_2019.zip") as z, z.open("unipi_ais_dynamic_dec2019.csv") as s, open("2019-12/unipi_ais_dynamic_dec2019.csv","wb") as d:
        shutil.copyfileobj(s, d, 1<<20)
for z in ["ais_static.zip","geodata.zip","noaa_weather.zip"]:
    with zipfile.ZipFile(z) as zf: zf.extractall(".")
PY
echo "[piraeus] (3/4) preprocess to NOAA-compatible CSV..."
"${PYTHON_BIN}" "${PIR}/scripts/00_preprocess_piraeus.py" \
  --input "${PIR}/data_raw/2019-12/unipi_ais_dynamic_dec2019.csv" \
  --static "${PIR}/data_raw/ais_static/unipi_ais_static.csv" \
  --output "${PIR}/data_raw_preprocessed/2019-12" --split-per-day
echo "[piraeus] (4/4) run 13-stage pipeline..."
JOBS=${JOBS} PYTHON_BIN=${PYTHON_BIN} bash "${PIR}/scripts/run_pipeline_piraeus_2019_12.sh"

# -------------------- Norway --------------------
NOR="${ROOT}/norway_ship_trajectory_datasets"
mkdir -p "${NOR}/data_raw" "${NOR}/logs"
echo "[norway] (1/4) fetch from Kystdatahuset open API (no token needed)..."
"${PYTHON_BIN}" "${NOR}/scripts/01_fetch_kystdatahuset.py" \
  --bbox "10.50,59.80,10.85,60.05" --start 2025-09-01 --days 7 \
  --realtime-polls 8 --realtime-interval-sec 180 --period 2025-09
echo "[norway] (2/4) preprocess JSON to NOAA-compatible CSV..."
"${PYTHON_BIN}" "${NOR}/scripts/02_preprocess_norway.py" \
  --raw-dir "${NOR}/data_raw/2025-09" --output "${NOR}/data_raw_preprocessed/2025-09"
echo "[norway] (3/4) run 13-stage pipeline..."
JOBS=${JOBS} PYTHON_BIN=${PYTHON_BIN} bash "${NOR}/scripts/run_pipeline_norway_2025_09.sh"

# -------------------- stage 15-16: standard_track + env/social context --------------------
echo "[piraeus] (5/6) stage 15 — standard_track_v1 curated subset..."
"${PYTHON_BIN}" "${PIR}/multi_type_mini_bench_build/build_standard_track_v1.py" \
  --benchmark-root "${PIR}/benchmark/core" \
  --output-root    "${PIR}/multi_type_mini_bench_build/standard_track_v1" \
  --train-target 8000 --val-target 1200 --test-target 1500
echo "[piraeus] (6/6) stage 16 — context_v1 (env-SDF + social neighbors via Overpass)..."
"${PYTHON_BIN}" "${PIR}/multi_type_mini_bench_build/build_standard_track_context_v1.py" \
  --track-root    "${PIR}/multi_type_mini_bench_build/standard_track_v1" \
  --stage10-root  "${PIR}/data_interim/10_minlen_filtered/partitions" \
  --osm-cache-dir "${PIR}/multi_type_mini_bench_build/osm_cache" \
  --output-dir    "${PIR}/multi_type_mini_bench_build/standard_track_v1/context_v1" \
  --log-every 50

echo "[norway] (5/6) stage 15 — standard_track_v1 (smaller targets, train-only)..."
"${PYTHON_BIN}" "${NOR}/multi_type_mini_bench_build/build_standard_track_v1.py" \
  --benchmark-root "${NOR}/benchmark/core" \
  --output-root    "${NOR}/multi_type_mini_bench_build/standard_track_v1" \
  --train-target 800 --val-target 100 --test-target 100
echo "[norway] (6/6) stage 16 — context_v1..."
"${PYTHON_BIN}" "${NOR}/multi_type_mini_bench_build/build_standard_track_context_v1.py" \
  --track-root    "${NOR}/multi_type_mini_bench_build/standard_track_v1" \
  --stage10-root  "${NOR}/data_interim/10_minlen_filtered/partitions" \
  --osm-cache-dir "${NOR}/multi_type_mini_bench_build/osm_cache" \
  --output-dir    "${NOR}/multi_type_mini_bench_build/standard_track_v1/context_v1" \
  --log-every 50

# -------------------- visualisations --------------------
echo "[viz] sample trajectories..."
mkdir -p "${ROOT}/figures/piraeus" "${ROOT}/figures/norway"
"${PYTHON_BIN}" "${ROOT}/scripts/visualize_sample_trajectories.py" \
  --dataset Piraeus_ship_trajectory_datasets --out "${ROOT}/figures/piraeus"
"${PYTHON_BIN}" "${ROOT}/scripts/visualize_sample_trajectories.py" \
  --dataset norway_ship_trajectory_datasets  --out "${ROOT}/figures/norway"

echo "============================================================"
echo "  DONE."
echo "  Outputs per dataset:"
echo "    data_raw/                                  original source files"
echo "    data_raw_preprocessed/                     NOAA-compatible daily CSVs"
echo "    data_interim/{01..12}/                     per-stage outputs"
echo "    benchmark/                                 stage-13 windowed benchmark (core + full)"
echo "    multi_type_mini_bench_build/standard_track_v1/             stage-15 curated subset"
echo "    multi_type_mini_bench_build/standard_track_v1/context_v1/  stage-16 env-SDF + social"
echo "  Top-level:"
echo "    figures/{piraeus,norway}/sample_trajectories.png"
echo "    PIPELINE_NOTES.md   DMA pipeline reading + 5 cross-domain patches"
echo "    REPORT.md           full summary + comparison table"
echo "============================================================"

# ============================================================
# Track B (30 min hist / 60 min pred) — long-horizon benchmark
# Re-runs stages 10b→11→12→13 + standard_track + context for
# each dataset, reading stage-10 output from the dataset's
# existing tree (no need to re-run stages 01–10).
# ============================================================
echo "[track-b] (1/2) running 4 datasets sequentially"
for DS in Piraeus NOAA Norway DMA; do
  ENRICH=""
  if [ "$DS" = "Norway" ]; then
    ENRICH="${NOR}/data_raw/vesselfinder_cache.jsonl"
  fi
  echo "[track-b] $DS"
  bash "${ROOT}/track_b/scripts/run_track_b.sh" "$DS" "$ENRICH"
done
echo "[track-b] (2/2) outputs at track_b/<DATASET>/multi_type_mini_bench_build/standard_track_v1/{,context_v1/}"

# ============================================================
# Optional: Norway ship-type enrichment via VesselFinder
# (run BEFORE Track B if you want enrichment-aware Norway Track B)
# ============================================================
echo "[enrich] Norway MMSI enrichment (one-time, ≈15 min)"
"${PYTHON_BIN}" "${ROOT}/scripts/extras/enrich_norway_static.py" \
  --mmsi-list "${NOR}/data_raw/unknown_mmsi_for_enrichment.txt" \
  --delay 2.0 || true
"${PYTHON_BIN}" "${ROOT}/scripts/extras/apply_unified_taxonomy.py" \
  --root "${NOR}" --enrichment "${NOR}/data_raw/vesselfinder_cache.jsonl" || true

# ============================================================
# v2 (2026-06-13): Piraeus historical-OSM rebuild + Stage 17 +
# dual-subset publish. See SUMMARY_v2.md.
# ============================================================
echo "[v2] (1/4) download Geofabrik 2020-01-01 Greece OSM if missing"
PIR_HIST="${PIR}/data_raw/historical_osm"
mkdir -p "${PIR_HIST}"
if [ ! -f "${PIR_HIST}/greece-200101.osm.pbf" ]; then
  curl -L --fail --retry 3 -C - \
    -o "${PIR_HIST}/greece-200101.osm.pbf" \
    https://download.geofabrik.de/europe/greece-200101.osm.pbf
fi
echo "[v2] (2/4) parse PBF → Piraeus 2019 OSM tile cache"
PIR_2019OSM_CACHE="${PIR}/multi_type_mini_bench_build/standard_track_v1/context_v1_2019osm/environment/osm_cache"
"${PYTHON_BIN}" "${ROOT}/scripts/extras/pbf_to_tile_cache.py" \
  --pbf "${PIR_HIST}/greece-200101.osm.pbf" \
  --out-cache "${PIR_2019OSM_CACHE}" \
  --bbox "37.0,22.5,38.5,24.0"
echo "[v2] (3/4) rebuild Piraeus context against 2020-01-01 OSM"
"${PYTHON_BIN}" "${PIR}/multi_type_mini_bench_build/build_standard_track_context_v1.py" \
  --track-root "${PIR}/multi_type_mini_bench_build/standard_track_v1" \
  --stage10-root "${PIR}/data_interim/10_minlen_filtered/partitions" \
  --osm-cache-dir "${PIR_2019OSM_CACHE}/tiles" \
  --output-dir "${PIR}/multi_type_mini_bench_build/standard_track_v1/context_v1_2019osm" \
  --skip-social --log-every 5000

echo "[v2] (4/4) Stage 17 OSM-temporal-consistency + dual-subset publish, Track A + B"
for ds_path in \
    "DMA:/mnt/nfs/kun/DeepJSCC/ship_trajectory_datesets" \
    "NOAA:/mnt/nfs/kun/DeepJSCC/NOAA_ship_trajectory_datasets" \
    "Piraeus:${PIR}" \
    "Norway:${NOR}"; do
  ds="${ds_path%%:*}"; root="${ds_path##*:}"
  echo "[v2 stage 17] $ds Track A"
  "${PYTHON_BIN}" "${ROOT}/scripts/extras/stage_17_osm_temporal_consistency.py" \
    --track-root   "${root}/multi_type_mini_bench_build/standard_track_v1" \
    --context-root "${root}/multi_type_mini_bench_build/standard_track_v1/context_v1" \
    --output-dir   "${root}/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency"
  "${PYTHON_BIN}" "${ROOT}/scripts/extras/publish_dual_subset.py" \
    --track-root   "${root}/multi_type_mini_bench_build/standard_track_v1" \
    --flags-root   "${root}/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency"
done

# Piraeus extra: stage 17 against 2019 OSM
"${PYTHON_BIN}" "${ROOT}/scripts/extras/stage_17_osm_temporal_consistency.py" \
  --track-root   "${PIR}/multi_type_mini_bench_build/standard_track_v1" \
  --context-root "${PIR}/multi_type_mini_bench_build/standard_track_v1/context_v1_2019osm" \
  --output-dir   "${PIR}/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency_2019osm"

for ds in DMA NOAA Piraeus Norway; do
  echo "[v2 stage 17] $ds Track B"
  "${PYTHON_BIN}" "${ROOT}/scripts/extras/stage_17_osm_temporal_consistency.py" \
    --track-root   "${ROOT}/track_b/${ds}/multi_type_mini_bench_build/standard_track_v1" \
    --context-root "${ROOT}/track_b/${ds}/multi_type_mini_bench_build/standard_track_v1/context_v1" \
    --output-dir   "${ROOT}/track_b/${ds}/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency"
  "${PYTHON_BIN}" "${ROOT}/scripts/extras/publish_dual_subset.py" \
    --track-root   "${ROOT}/track_b/${ds}/multi_type_mini_bench_build/standard_track_v1" \
    --flags-root   "${ROOT}/track_b/${ds}/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency"
done

echo "[v2] DONE — see SUMMARY_v2.md"
