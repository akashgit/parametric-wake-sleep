#!/bin/bash
# usage: p1_watch.sh STALL_MIN MAX_MIN TAG...  -- exits on: > 150 ssh failures in 10 min (ssh255.log), a stall (no new records in any TAG for STALL_MIN while a stuck_practice
# process runs), INFRA > 25% of a TAG's records (after 20), all stuck_practice processes gone, or the MAX_MIN heartbeat.
cd ~/frontier-math/wake-sleep; S=$1; M=$2; shift 2; t0=$(date +%s); last=$(date +%s); prev=""
prog() { for t in "$@"; do f=runs/bp/p1/$t.jsonl; [ -f $f ] || { echo "$t 0"; continue; }
  python3 -c "
import json,sys; R=[json.loads(l) for l in open('$f')]; inf=sum(1 for r in R if r.get('infra')); ok=sum(1 for r in R if r.get('ok'))
print('$t', len(R), 'records', ok, 'cracked', inf, 'infra')"; done; }
while true; do
  sleep 60; now=$(date +%s); cur=$(cat $(for t in "$@"; do echo runs/bp/p1/$t.jsonl; done) 2>/dev/null | wc -l)
  [ "$cur" != "$prev" ] && { last=$now; prev=$cur; }
  for t in "$@"; do f=runs/bp/p1/$t.jsonl; [ -f $f ] || continue
    bad=$(python3 -c "
import json; R=[json.loads(l) for l in open('$f')]; inf=sum(1 for r in R if r.get('infra'))
print(1 if len(R) >= 20 and inf > 0.25 * len(R) else 0)"); [ "$bad" = 1 ] && { echo "ALERT INFRA > 25% in $t"; prog "$@"; exit 1; }; done
  if ! pgrep -f "stuck_practice.py" > /dev/null; then echo "ALL stuck_practice processes finished $(date +%H:%M)"; prog "$@"; exit 0; fi
  [ $(( (now - last) / 60 )) -ge $S ] && { echo "ALERT STALL: no new P1 records for $S min $(date +%H:%M)"; prog "$@"; exit 1; }
  n255=$(wc -l < /tmp/pc/logs/ssh255.log); hist="$hist $n255"; set -- "$@"; old=$(echo $hist | awk '{print $(NF>10 ? NF-10 : 1)}')
  [ $(( n255 - old )) -gt 150 ] && { echo "ALERT SSH STORM: $(( n255 - old )) ssh failures in 10 min $(date +%H:%M) (minic proxy rate limit?)"; prog "$@"; exit 1; }
  [ $(( (now - t0) / 60 )) -ge $M ] && { echo "HEARTBEAT $(date +%H:%M)"; prog "$@"; exit 0; }
done
