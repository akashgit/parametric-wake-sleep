#!/bin/bash
# Exits with one line when something needs a look: round errors file non-empty, an arm with >25% infra records (n >= 40),
# or after MAX minutes as a heartbeat (prints the progress table).     bash health_watch.sh R [MAX_MIN=40]
W=~/frontier-math/wake-sleep; R=$1; MAX=${2:-40}; t0=$(date +%s)
while true; do
  [ -s $W/runs/bp/clean/round${R}_errors ] && { echo "ERRORS $(date +%H:%M): $(tr '\n' ' ' < $W/runs/bp/clean/round${R}_errors)"; exit 0; }
  bad=$(python3 $W/scripts/analysis/progress.py $R 2>/dev/null | python3 -c "
import sys,re
for l in sys.stdin:
    for arm,n,ok,inf in re.findall(r'(\w+) (\d+) tried, (\d+) ok, (\d+) infra', l):
        if int(n) >= 40 and int(inf) > 0.25*int(n): print(l.split()[0], arm, n, inf)")
  [ -n "$bad" ] && { echo "INFRA $(date +%H:%M): $bad"; exit 0; }
  [ $(( $(date +%s) - t0 )) -gt $((MAX*60)) ] && { echo "HEARTBEAT $(date +%H:%M)"; python3 $W/scripts/analysis/progress.py $R; exit 0; }
  sleep 120
done
