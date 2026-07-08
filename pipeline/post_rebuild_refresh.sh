#!/usr/bin/env bash
# Post-rebuild refresh: wait for the env rebuild PIDs to finish, then
# re-run stage 17 on the freshly-built SDFs and republish the dual
# subset CSVs.
#
# Usage:
#   PIRAEUS_PID=<pid> DMA_PID=<pid> NORWAY_PID=<pid> bash post_rebuild_refresh.sh
#
# If a PID is empty or zero, the corresponding refresh is skipped.

set -uo pipefail
ROOT=/mnt/nfs/kun/DeepJSCC/Agent_paper_exp_ALL_folder/Cross-domain-datasets
PY=/mnt/nfs/kun/conda_envs/deepjscc/bin/python
LOG_DIR=$ROOT/logs/global
mkdir -p "$LOG_DIR"
LOG=$LOG_DIR/post_rebuild_refresh.log
exec >>"$LOG" 2>&1
echo "[$(date)] post_rebuild_refresh starting"

PIRAEUS_PID="${PIRAEUS_PID:-0}"
DMA_PID="${DMA_PID:-0}"
NORWAY_PID="${NORWAY_PID:-0}"
echo "[$(date)] PIRAEUS_PID=$PIRAEUS_PID DMA_PID=$DMA_PID NORWAY_PID=$NORWAY_PID"

wait_pid () {
  local pid="$1"; local name="$2"
  if [ "$pid" = "0" ] || [ -z "$pid" ]; then
    echo "[$(date)] $name: no PID, skip"; return 1
  fi
  while kill -0 "$pid" 2>/dev/null; do sleep 60; done
  echo "[$(date)] $name PID=$pid exited"
  return 0
}

# ---- Piraeus 2019 ----
if wait_pid "$PIRAEUS_PID" "Piraeus 2019 rebuild"; then
  PIR=$ROOT/Piraeus_ship_trajectory_datasets
  CTX19=$PIR/multi_type_mini_bench_build/standard_track_v1/context_v1_2019osm
  FLAG19=$PIR/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency_2019osm
  $PY $ROOT/scripts/extras/stage_17_osm_temporal_consistency.py \
    --track-root  $PIR/multi_type_mini_bench_build/standard_track_v1 \
    --context-root $CTX19 \
    --output-dir  $FLAG19 2>&1
  # Re-publish Piraeus dual subset against 2019 OSM (default recommended)
  $PY $ROOT/scripts/extras/publish_dual_subset.py \
    --track-root  $PIR/multi_type_mini_bench_build/standard_track_v1 \
    --flags-root  $FLAG19 2>&1
fi

# ---- DMA ----
if wait_pid "$DMA_PID" "DMA env rebuild"; then
  DMA=/mnt/nfs/kun/DeepJSCC/ship_trajectory_datesets
  $PY $ROOT/scripts/extras/stage_17_osm_temporal_consistency.py \
    --track-root  $DMA/multi_type_mini_bench_build/standard_track_v1 \
    --context-root $DMA/multi_type_mini_bench_build/standard_track_v1/context_v1 \
    --output-dir  $DMA/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency 2>&1
  $PY $ROOT/scripts/extras/publish_dual_subset.py \
    --track-root  $DMA/multi_type_mini_bench_build/standard_track_v1 \
    --flags-root  $DMA/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency 2>&1
fi

# ---- Norway ----
if wait_pid "$NORWAY_PID" "Norway env rebuild"; then
  NW=$ROOT/norway_ship_trajectory_datasets
  $PY $ROOT/scripts/extras/stage_17_osm_temporal_consistency.py \
    --track-root  $NW/multi_type_mini_bench_build/standard_track_v1 \
    --context-root $NW/multi_type_mini_bench_build/standard_track_v1/context_v1 \
    --output-dir  $NW/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency 2>&1
  $PY $ROOT/scripts/extras/publish_dual_subset.py \
    --track-root  $NW/multi_type_mini_bench_build/standard_track_v1 \
    --flags-root  $NW/multi_type_mini_bench_build/standard_track_v1/osm_temporal_consistency 2>&1
fi

echo "[$(date)] post_rebuild_refresh DONE"
