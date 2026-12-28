#!/bin/bash
# Overnight chain for the teacher-apprentice experiment (docs/self_extension/LEAP.md), rerun after the 26 Dec checker fixes
# (an OOM-killed Lean check used to count as a pass; teach2 dropped every answer; Lean checks now capped at 16 GB each).
#  1. cycle 1: apprentice m1 (trained on its own cycle-0 proofs; wsp2:8301, Lean on wsp2) vs the frozen prover (wsp:8305, Lean on wsp),
#     same steps (unsolved after cycle 0), 16 samples each.     In parallel: bptransfer (m1 copy on wsp:8306, whole theorems of files 1-14).
#  2. apply the audit to cycle-0 steps and system proofs, then top up cycle 1 / 101 on any step the audit demoted.
#  3. adaptive teacher: Opus breaks each unsolved step of a ladder with <= 2 steps left into a sub-ladder; both arms practise the new steps.
#  4. assemble, report, then cycle 2 (teach_cycle.sh 2: train m2 on all apprentice proofs of cycles 0-1).
set -u; RH=~/frontier-math/wake-sleep/proofcomp/rh; R=~/frontier-math/wake-sleep/runs/bp/det1; cd $RH
export LEAN_THREADS=6 LEAN_MEM=16000; A="python3 bpteach.py det1"
APP="--arm bpapp1@8301 --n 16 --par 20 --solved-cycles 0"; CTL="--arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles 0"
W2="env LEAN_REMOTE=wsp2.minic BP_SLOTS=24"; W1="env LEAN_REMOTE=wsp.minic BP_SLOTS=36 LEAN_THREADS=4"
echo "== $(date +%H:%M) cycle 1 (both arms) + transfer test"
$W2 $A practice 1 $APP --no-sub >> $R/practice1.log 2>&1 & P1=$!
$W1 $A practice 101 $CTL --no-sub >> $R/practice101.log 2>&1 & P2=$!
$W1 python3 bptransfer.py det1 bpapp1w@8306 --n 8 >> $R/transfer_bpapp1w.log 2>&1 &
wait $P1 $P2
echo "== $(date +%H:%M) audit"
while pgrep -f "bpteach[.]py det1 audit" > /dev/null; do sleep 60; done
$W1 $A audit --cycles 0 --apply >> $R/audit.log 2>&1; tail -n 2 $R/audit.log
$W2 $A practice 1 $APP --no-sub >> $R/practice1.log 2>&1 & P1=$!          # top-up: steps the audit demoted
$W1 $A practice 101 $CTL --no-sub >> $R/practice101.log 2>&1 & P2=$!
wait $P1 $P2
python3 /tmp/pc/miss/cycle_cmp.py 1
echo "== $(date +%H:%M) adaptive teacher"
$W1 $A teach2 --max-left 2 --par 12 >> $R/teach2.log 2>&1; grep -c "sub-ladder ok" $R/teach2.log
$W2 $A practice 1 $APP >> $R/practice1.log 2>&1 & P1=$!                     # the sub-ladder steps, both arms
$W1 $A practice 101 $CTL >> $R/practice101.log 2>&1 & P2=$!
wait $P1 $P2
$W1 $A assemble >> $R/assemble.log 2>&1; $A report
echo "== $(date +%H:%M) cycle 2"
bash ~/frontier-math/wake-sleep/scripts/teach_cycle.sh 2
echo "== $(date +%H:%M) chain done"
