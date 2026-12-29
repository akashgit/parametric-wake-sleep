#!/bin/bash
# Driver of the clean replication, v2 (docs/self_extension/STATE.md §0): global_round2.sh rounds FIRST..LAST on the 4 sets.
# Waits until the helper of round FIRST is served if its training is already running (started by the v1 driver).
#     bash rounds_v2.sh [FIRST=1] [LAST=3]
W=~/frontier-math/wake-sleep; F=${1:-1}; L=${2:-3}
if pgrep -f "[t]rain_bp|ssh wsp3.minic for p" > /dev/null || ssh wsp3.minic pgrep -f "[t]rain_bp" > /dev/null; then
  echo "== $(date +%H:%M) waiting for the running bpc$F training"; for i in $(seq 180); do curl -s -m 5 localhost:8308/v1/models | grep -q "\"bpc$F\"" && break; sleep 20; done
fi
for R in $(seq $F $L); do bash $W/scripts/global_round2.sh $R det1 det2 der1 con1 || { echo "ABORT in round $R"; exit 1; }; done
echo "== $(date +%H:%M) rounds done"; python3 $W/scripts/opus_spend.py | head -1
