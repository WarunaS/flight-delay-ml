#!/usr/bin/env bash
# Reproduce every result from the monthly BTS ZIPs (see README_1885.txt).
#   scripts/run_all.sh              main study (data/raw, 2024-25): validation results
#   scripts/run_all.sh --final      also open the test partition ONCE (Gate 4)
#   scripts/run_all.sh --synthetic  pipeline smoke test on synthetic data
# Replication study (2006-08, Data Expo archive):
#   DATA=dataexpo RAW=data/raw/dataexpo scripts/run_all.sh [--final]
set -euo pipefail
shopt -s nullglob
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
DATA=${DATA:-bts}        # dataset name in models/ and reports/
RAW=${RAW:-data/raw}     # folder holding bts_YYYY_MM.zip
export RUN_ID=${RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)}   # one --final run = one test-set opening

if [[ "${1:-}" == "--synthetic" ]]; then
  $PY scripts/train_stage1.py --synthetic
  for s in stage2_conformal stage3_risk; do $PY scripts/$s.py --data synthetic; done
  $PY scripts/export_app.py --data synthetic
  exit 0
fi

zips=("$RAW"/bts_*.zip)
if (( ${#zips[@]} == 0 )); then echo "No bts_YYYY_MM.zip in $RAW. See README_1885.txt." >&2; exit 2; fi
for zip in "${zips[@]}"; do
  name=$(basename "$zip" .zip)                     # bts_2025_01
  $PY scripts/gate1.py "${name:4:4}" "$((10#${name:9:2}))" --zip "$zip" || echo "Gate 1 FAILED for $zip"
done
$PY scripts/train_stage1.py --tag "$DATA" --zips "${zips[@]}"
$PY scripts/stage2_conformal.py --data "$DATA"
$PY scripts/stage2_conformal.py --data "$DATA" --model lgbm_base
$PY scripts/stage3_risk.py --data "$DATA"
$PY scripts/export_app.py --data "$DATA"
if [[ "${1:-}" == "--final" ]]; then
  $PY scripts/stage2_conformal.py --data "$DATA" --final
  $PY scripts/stage2_conformal.py --data "$DATA" --final --model lgbm_base
  $PY scripts/stage3_risk.py --data "$DATA" --final
fi
