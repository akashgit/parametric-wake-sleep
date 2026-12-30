#!/bin/bash
# Watch an adaptive-protocol run (+ the long sessions): exits on a stall, an INFRA burst, Opus spend near the cap, or a heartbeat.
#   bash scripts/adaptive_watch.sh NAME STALL_MIN MAX_MIN
NAME=$1; STALL=$2; MAX=$3; cd ~/frontier-math/wake-sleep; D=runs/bp/adapt/$NAME
t0=$(date +%s); last=$(date +%s); prev=-1; prevs=-1
while true; do
  sleep 300
  n=$(cat $D/res.jsonl $D/coach.jsonl 2>/dev/null | wc -l); s=$(cat runs/bp/session_long/calls.jsonl 2>/dev/null | wc -l)
  if [ "$n" != "$prev" ] || [ "$s" != "$prevs" ]; then last=$(date +%s); prev=$n; prevs=$s; fi
  inf=$(find $D/infra.jsonl -mmin -10 2>/dev/null | head -1); ni=$( [ -n "$inf" ] && wc -l < $D/infra.jsonl || echo 0)
  sp=$(python3 scripts/opus_spend.py | head -1 | sed 's/.*experiments \$\([0-9.]*\).*/\1/')
  if [ $(( ($(date +%s) - last) / 60 )) -ge $STALL ]; then echo "ALERT STALL: no new records for $STALL min $(date +%H:%M)"; tail -3 $D/logs/driver.log; exit 1; fi
  if [ "$ni" -gt 60 ]; then echo "ALERT INFRA: $ni infra records $(date +%H:%M)"; tail -3 $D/infra.jsonl | cut -c1-200; exit 1; fi
  if python3 -c "import sys; sys.exit(0 if float('$sp') > 1005 else 1)"; then echo "ALERT SPEND: experiments \$$sp"; exit 1; fi
  if ! pgrep -f "adaptive_run.sh $NAME" > /dev/null && ! pgrep -f "session_long.sh" > /dev/null; then echo "ALL DONE $(date +%H:%M)"; exit 0; fi
  if [ $(( ($(date +%s) - t0) / 60 )) -ge $MAX ]; then echo "HEARTBEAT $(date +%H:%M) records $n sessions $s spend \$$sp"; tail -2 $D/logs/driver.log; exit 0; fi
done
