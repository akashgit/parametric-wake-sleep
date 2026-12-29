#!/bin/bash
# Active watch of the clean redo (run in the background; it exits with ONE line when something needs a look, then relaunch it):
#   STAGE  a new "== ..." stage line or an ABORT in the redo log;
#   STALL  no new step / system / teach2 records for STALL minutes while bpteach processes run (28 Dec: one stuck step cost 3 h);
#   OLDLEAN a remote Lean check older than 40 min (a killed ssh used to leave the remote lean running for hours).
#     bash stall_watch.sh [STALL_MIN=20] [LOG=/tmp/pc/logs/redo_clean.log]
STALL=${1:-20}; LOG=${2:-/tmp/pc/logs/redo_clean.log}; BP=~/frontier-math/wake-sleep/runs/bp
stages() { grep -cE "^== |ABORT" $LOG 2>/dev/null; }
sz() { cat $BP/*/steps.jsonl $BP/*/system*.jsonl $BP/*/teach2.jsonl 2>/dev/null | wc -c; }
n0=$(stages); s0=$(sz); last=$(date +%s); i=0
while true; do
  sleep 120; i=$((i+1))
  n=$(stages); [ "$n" -gt "$n0" ] && { echo "STAGE $(date +%H:%M): $(grep -E '^== |ABORT' $LOG | tail -1)"; exit 0; }
  s=$(sz)
  if [ "$s" -ne "$s0" ]; then s0=$s; last=$(date +%s)
  elif pgrep -f "[b]pteach.py" > /dev/null && [ $(( $(date +%s) - last )) -gt $((STALL * 60)) ]; then
    echo "STALL $(date +%H:%M): no new records for $STALL min; running: $(pgrep -fl '[b]pteach.py' | awk '{print $4, $5, $6}' | sort | uniq -c | tr '\n' ';')"; exit 0; fi
  if [ $((i % 5)) -eq 0 ]; then
    for h in wsp wsp2 wsp3; do
      o=$(ssh -o ConnectTimeout=20 $h.minic 'now=$(date +%s); for p in $(pgrep -x lean); do ls=$(ps -o lstart= -p $p); [ -z "$ls" ] && continue; st=$(date -d "$ls" +%s); [ $((now-st)) -gt 2400 ] && echo -n "$p:$(( (now-st)/60 ))min "; done' 2>/dev/null)
      [ -n "$o" ] && { echo "OLDLEAN $(date +%H:%M) on $h: $o"; exit 0; }
    done
  fi
done
