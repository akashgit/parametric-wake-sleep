#!/bin/bash
# Block until a milestone (an online-sleep cycle finishes or fails, a driver stops, a run finishes, or every STEP more files
# completed across runs) or MAX seconds pass; then print the status.   bash wait_milestone.sh [MAX=7200] [STEP=6]
MAX=${1:-7200}; STEP=${2:-6}; RUNS=~/frontier-math/wake-sleep/runs/proofcomp_rh
key() {
  ls /tmp/pc/online/*/ 2>/dev/null | tr '\n' ' '
  grep -h "FAILED" /tmp/pc/logs/frames3*skill.log 2>/dev/null | wc -l
  ls $RUNS/frames*/frames/score.json 2>/dev/null | wc -l
  for r in frames3cap frames3capskill frames3rag frames3ragskill frames2c0 frames2text; do
    [ -f $RUNS/$r/frames/score.json ] || pgrep -f "rhrun.py .* $r " >/dev/null || echo "$r down"; done
  python3 -c "
import json,glob; print(sum(len(json.load(open(p))) for p in glob.glob('$RUNS/frames[23]*/frames/chunks.json')) // $STEP)"
}
k0=$(key); t=0
while [ $t -lt $MAX ]; do sleep 60; t=$((t + 60)); [ "$(key)" != "$k0" ] && break; done
bash ~/frontier-math/wake-sleep/scripts/status.sh
