#!/bin/bash
# Redo everything the 24 GB `ulimit -d` cap broke (27 Dec 04:16-08:30: heavy files could not even start Lean's threads -> INFRA).
# Memory is now guarded by scripts/lean_watchdog.sh on wsp/wsp2 (kills a check above 12 GB anonymous memory, marks it as a memory hog).
# INFRA records are retried everywhere: steps (practice skips only non-INFRA tries), teacher answers (re-checked, not re-bought),
# transfer theorems, audit entries.
set -u; RH=~/frontier-math/wake-sleep/proofcomp/rh; R=~/frontier-math/wake-sleep/runs/bp/det1; cd $RH
export LEAN_THREADS=4 LEAN_MEM=16000; A="python3 bpteach.py det1"
W2="env LEAN_REMOTE=wsp2.minic BP_SLOTS=24"; W1="env LEAN_REMOTE=wsp.minic BP_SLOTS=36"
echo "== $(date +%H:%M) phase 1: teacher re-checks, transfer retries, audit retries"
$W1 $A teach2 --max-left 2 --par 12 >> $R/teach2.log 2>&1 & T2=$!
$W1 python3 bptransfer.py det1 bpfrozenw@8305 --n 8 >> $R/transfer_bpfrozenw.log 2>&1 & TR=$!
$W1 $A audit --cycles 0 --apply --par 16 >> $R/audit.log 2>&1; grep "^AUDIT\|^APPLIED" $R/audit.log | tail -n 2
wait $T2; grep -c "sub-ladder ok" $R/teach2.log
echo "== $(date +%H:%M) phase 2: cycle 1 retries (m1 copy on wsp:8306) + sub-ladder steps"
$W2 $A practice 1 --arm bpapp1w@8306 --n 16 --par 20 --solved-cycles 0 >> $R/practice1.log 2>&1 & P1=$!
$W1 $A practice 101 --arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles 0 >> $R/practice101.log 2>&1 & P2=$!
wait $P1 $P2; python3 /tmp/pc/miss/cycle_cmp.py 1
echo "== $(date +%H:%M) phase 3: cycle 2 retries (m2 on wsp2:8301)"
$W2 $A practice 2 --arm bpapp2@8301 --n 16 --par 20 --solved-cycles 0,1 >> $R/practice2.log 2>&1 & P1=$!
$W1 $A practice 102 --arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles 0,1 >> $R/practice102.log 2>&1 & P2=$!
wait $P1 $P2; python3 /tmp/pc/miss/cycle_cmp.py 2
echo "== $(date +%H:%M) phase 4: assemble"
$W1 $A assemble >> $R/assemble.log 2>&1; $A report
wait $TR; tail -n 1 $R/transfer_bpfrozenw.log
echo "== $(date +%H:%M) done"
