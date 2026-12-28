#!/bin/bash
# After cycle-0 practice: cycle 1 (control vs slept apprentice), adaptive teacher on near-complete ladders, cycle 2.
R=~/frontier-math/wake-sleep/runs/bp/det1; RH=~/frontier-math/wake-sleep/proofcomp/rh; S=~/frontier-math/wake-sleep/scripts
while pgrep -f "teach_loop[.]sh" >/dev/null || pgrep -f "bpteach[.]py det1 (teach|practice)" >/dev/null; do sleep 60; done
echo "== $(date +%H:%M) cycle 0 finished"; cd $RH && python3 bpteach.py det1 report
bash $S/teach_cycle.sh 1
echo "== $(date +%H:%M) adaptive teacher (ladders with <= 2 unsolved steps)"
cd $RH && LEAN_REMOTE=wsp2.minic BP_SLOTS=48 LEAN_THREADS=6 python3 bpteach.py det1 teach2 --max-left 2 --par 12 >> $R/teach2.log 2>&1
tail -n 1 $R/teach2.log
bash $S/teach_cycle.sh 2
echo "== $(date +%H:%M) chain done"
