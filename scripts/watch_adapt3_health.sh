#!/bin/bash
# Health watcher for the adaptive3 run: exits (= notifies) with an ALERT line on any of the failure modes seen before.
#   bash scripts/watch_adapt3_health.sh NAME DRIVER_PID O_PID [INTERVAL=180]     (O_PID 0 = the O arm is finished: skip its checks)
# Local checks only (no ssh, so it never adds load on the minic gateway):
#  - more than one tun.sh loop, or more than one `ssh -L` forward, for any prover port (the 30 Dec gateway rate-limit storm)
#  - a plain bpc3 server down on 2 checks in a row; a specialist port down for > 15 min (the driver restarts them between rounds)
#  - infrastructure failures piling up: > 25 new practice infra records, or > 3 new coach INFRA lines, in one interval
#  - "Rate limit" anywhere in the run's logs; a minic host unreachable on 2 resource-watcher checks in a row
#  - the O arm dying before all 48 theorems are done, or no O output for 50 min; the driver dying
#  - Opus answers coming back empty (a coach record whose every item failed for lack of a code block) more than 3 times
#  - experiments spend within $25 of the cap
set -u
NAME=$1; DP=$2; OP=$3; INT=${4:-180}
cd ~/frontier-math/wake-sleep; DD=runs/bp/adapt3/$NAME; L=$DD/logs
PLAIN="8325 8308 8301 8332 8336"; SPEC="8340 8341 8342 8343"
alert() { echo "ALERT $(date +%H:%M) $*"; exit 0; }
cnt() { [ -f "$1" ] && wc -l < "$1" | tr -d ' ' || echo 0; }
i0=$(cnt $DD/infra.jsonl); c0=$(cat $L/coach_*.log 2>/dev/null | grep -c INFRA); r0=$(cat $L/*.log 2>/dev/null | grep -ci "rate limit")
spec_down_since=""; for p in $PLAIN; do eval "down_$p=0"; done; o_last=$(date +%s); o_size=$(cnt $L/opusalone.log)
while true; do
  sleep $INT; now=$(date +%s)
  for p in $PLAIN $SPEC; do
    nt=$(pgrep -f "tun.sh [^ ]* $p\$" | wc -l | tr -d ' '); ns=$(pgrep -f "L $p:localhost:$p " | wc -l | tr -d ' ')
    [ $nt -gt 1 ] && alert "$nt tun.sh loops for port $p (keep one)"
    [ $ns -gt 1 ] && alert "$ns ssh forwards for port $p (orphaned ssh -L)"
  done
  for p in $PLAIN; do
    if curl -s -m 10 localhost:$p/v1/models > /dev/null; then eval "down_$p=0"; else eval "down_$p=\$((down_$p + 1))"; fi
    eval "dn=\$down_$p"; [ $dn -ge 2 ] && alert "plain bpc3 server :$p not answering on 2 checks"
  done
  sd=0; for p in $SPEC; do curl -s -m 10 localhost:$p/v1/models > /dev/null || sd=1; done
  if [ $sd = 1 ]; then [ -z "$spec_down_since" ] && spec_down_since=$now; [ $((now - spec_down_since)) -gt 900 ] && alert "a specialist port (8340-8343) down for > 15 min"
  else spec_down_since=""; fi
  i1=$(cnt $DD/infra.jsonl); [ $((i1 - i0)) -gt 25 ] && alert "$((i1 - i0)) new practice infra failures in ${INT}s: $(tail -n 1 $DD/infra.jsonl | cut -c1-250)"; i0=$i1
  c1=$(cat $L/coach_*.log 2>/dev/null | grep -c INFRA); [ $((c1 - c0)) -gt 3 ] && alert "$((c1 - c0)) new coach INFRA lines"; c0=$c1
  r1=$(cat $L/*.log 2>/dev/null | grep -ci "rate limit"); [ $r1 -gt $r0 ] && alert "rate limit message in the logs: $(grep -hi 'rate limit' $L/*.log | tail -n 1 | cut -c1-200)"; r0=$r1
  for h in $(tail -n 30 /tmp/pc/logs/minic_watch.log 2>/dev/null | awk '/unreachable/{print $2}' | sort | uniq -c | awk '$1 >= 2 {print $2}'); do
    alert "host $h unreachable on 2 resource checks"
  done
  kill -0 $DP 2>/dev/null || { grep -q "=== DONE" $L/driver.log && alert "driver finished (normal)" || alert "driver process $DP gone"; }
  os=$(cnt $L/opusalone.log); [ $os -gt $o_size ] && { o_size=$os; o_last=$now; }
  if [ "$OP" != 0 ] && ! kill -0 $OP 2>/dev/null; then
    nd=$(python3 -c "import json; print(len({json.loads(l)['tid'] for l in open('$DD/opusalone.jsonl') if not json.loads(l).get('infra')}))" 2>/dev/null || echo 0)
    alert "O arm process ended with $nd of 48 theorems done"
  fi
  [ "$OP" != 0 ] && [ $((now - o_last)) -gt 3000 ] && alert "no O arm output for 50 min"
  ne=$(python3 -c "
import json
n=0
for l in open('$DD/coach.jsonl'):
    c=json.loads(l); v=list(c['results'].values())
    n+=bool(v) and all(x['kind']=='failed' and 'no \`\`\`lean4 block' in x.get('err','') for x in v)
print(n)" 2>/dev/null || echo 0)
  [ $ne -gt 3 ] && alert "$ne coach records with no code block at all (Opus answers empty?)"
  sp=$(python3 scripts/opus_spend.py 2>/dev/null | head -1 | sed -E 's/.*experiments \$([0-9.]+) of \$([0-9.]+).*/\1 \2/')
  read s cap <<< "$sp"; [ -n "${cap:-}" ] && python3 -c "import sys; sys.exit(0 if $s > $cap - 25 else 1)" && alert "experiments spend \$$s, within \$25 of the \$$cap cap"
done
