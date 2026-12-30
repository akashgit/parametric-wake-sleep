#!/bin/bash
# One-shot status of the adaptive3 run: bash scripts/adapt3_status.sh [NAME=main]
cd ~/frontier-math/wake-sleep; N=${1:-main}; L=runs/bp/adapt3/$N/logs; shopt -s nullglob
date +%H:%M; tail -n 3 $L/driver.log
R=$(grep -o "round [0-9]*" $L/driver.log | tail -n 1 | cut -d' ' -f2); echo "round $R"
[ -f $L/coach_$R.log ] && echo "coach r$R: $(grep -c "^coach r$R" $L/coach_$R.log) records, $(grep -c INFRA $L/coach_$R.log) infra"
for f in $L/practice_*_$R.log; do echo "$(basename $f): $(grep -c ': [0-9]*/[0-9]*' $f) items, $(grep -c ' INFRA ' $f) infra, $(grep -c 'PRACTICE DONE' $f) passes done"; done
[ -f $L/solve_$R.log ] && grep -h "so far" $L/solve_$R.log
echo "infra.jsonl: $([ -f runs/bp/adapt3/$N/infra.jsonl ] && wc -l < runs/bp/adapt3/$N/infra.jsonl || echo 0)"
pgrep -f "adaptive3_run.sh $N" > /dev/null && echo -n "driver ok; " || echo -n "DRIVER DOWN; "
for w in watch_adapt3.sh watch_adapt3_health.sh watch_minic.sh; do pgrep -f $w > /dev/null && echo -n "$w ok; " || echo -n "$w DOWN; "; done; echo
for p in 8325 8308 8301 8332 8336 8340 8341 8342 8343; do echo -n "$p:$(pgrep -f "tun.sh [^ ]* $p\$" | wc -l | tr -d ' ')/$(curl -s -m 5 -o /dev/null -w '%{http_code}' localhost:$p/v1/models) "; done; echo
tail -n 6 /tmp/pc/logs/minic_watch.log | awk '{print $1, $2, "disk", $4, "mem", $6, $7, $8}' | tr '\n' ';'; echo
python3 scripts/opus_spend.py | head -n 1
