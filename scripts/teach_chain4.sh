#!/bin/bash
# Resume of teach_chain3.sh after the 27 Dec fixes: the target's doc comment is no longer left between the file context and the
# ladder steps (a parse error that failed every step of 6 ladders under the strict checker), the audit re-checks whole-theorem
# proofs with their imports, Lean checks get a kernel data cap (ulimit -d 24 GB) and crash messages count as failures.
# In parallel: the frozen prover redoes the transfer test under identical conditions (the det1 baseline is from the older checker).
set -u; RH=~/frontier-math/wake-sleep/proofcomp/rh; R=~/frontier-math/wake-sleep/runs/bp/det1; cd $RH
export LEAN_THREADS=6 LEAN_MEM=16000; A="python3 bpteach.py det1"
APP="--arm bpapp1@8301 --n 16 --par 20 --solved-cycles 0"; CTL="--arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles 0"
W2="env LEAN_REMOTE=wsp2.minic BP_SLOTS=24"; W1="env LEAN_REMOTE=wsp.minic BP_SLOTS=36 LEAN_THREADS=4"
$W1 python3 bptransfer.py det1 bpfrozenw@8305 --n 8 >> $R/transfer_bpfrozenw.log 2>&1 &
echo "== $(date +%H:%M) audit"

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
wait; echo "== transfer (same conditions)"; tail -n 1 $R/transfer_bpfrozenw.log
