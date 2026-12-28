#!/bin/bash
# Cycle 1 (both arms in parallel on the same unsolved steps, sub-ladders excluded), then cycle 2 after the adaptive teacher.
export LEAN_REMOTE=wsp2.minic BP_SLOTS=48 LEAN_THREADS=6
R=~/frontier-math/wake-sleep/runs/bp/det1; RH=~/frontier-math/wake-sleep/proofcomp/rh; S=~/frontier-math/wake-sleep/scripts; cd $RH
echo "== $(date +%H:%M) cycle 1: control (frozen, wsp) and apprentice bpapp1 (wsp2) in parallel"
python3 bpteach.py det1 practice 101 --arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles 0 --no-sub >> $R/practice101.log 2>&1 &
python3 bpteach.py det1 practice 1 --arm bpapp1@8301 --n 16 --par 20 --solved-cycles 0 --no-sub >> $R/practice1.log 2>&1 &
wait
echo "== $(date +%H:%M) cycle 1 practice done"
while pgrep -f "bpteach[.]py det1 teach2" >/dev/null; do sleep 60; done
python3 bpteach.py det1 assemble >> $R/assemble.log 2>&1; python3 bpteach.py det1 report
bash $S/teach_cycle.sh 2
echo "== $(date +%H:%M) chain done"
