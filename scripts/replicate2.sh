#!/bin/bash
# Relaunch of replicate.sh after the CPU overload of 27 Dec (each Lean check ran ~100 threads: LEAN_NUM_THREADS is ignored, now
# `lean -j 2`; wsp/wsp2/wsp3 share one node). Every stage resumes: practice skips tried steps, the drivers skip done theorems,
# teach skips done targets, assemble skips proved ladders.
set -u; S=~/frontier-math/wake-sleep/scripts; RH=~/frontier-math/wake-sleep/proofcomp/rh; BP=~/frontier-math/wake-sleep/runs/bp
export LEAN_THREADS=2 LEAN_MEM=16000; cd $RH
( env LEAN_REMOTE=wsp2.minic BP_SLOTS=20 python3 bpteach.py det1 practice 2 --arm bpapp2@8301 --n 16 --par 12 --solved-cycles 0,1 >> $BP/det1/practice2.log 2>&1
  echo "== $(date +%H:%M) det1 cycle 2 done"; python3 /tmp/pc/miss/cycle_cmp.py 2 det1
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=20 python3 bpteach.py det1 assemble --arm app >> $BP/det1/assemble.log 2>&1
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=20 python3 bpteach.py det1 assemble --arm frozen >> $BP/det1/assemble_frozen.log 2>&1
  python3 /tmp/pc/miss/whole_cmp.py det1 ) &
( bash $S/stage0.sh det2; echo "== $(date +%H:%M) det2 stage 0 done" ) &
for run in der1:Derivatives:10 con1:Congruences:15; do IFS=: read r reg nf <<< "$run"
  ( env LEAN_REMOTE=wsp3.minic BP_SLOTS=24 OPUS_TAG=${r}_baseline python3 bpwake.py $r New/$reg --files $nf --arms bpbase3@8307 --n 8 --rounds 2 --opus-par 8 --prov-par 6 >> $BP/$r/driver.log 2>&1
    echo "== $(date +%H:%M) $r baseline done"; bash $S/stage0.sh $r; echo "== $(date +%H:%M) $r stage 0 done" ) &
done
wait
for R in 1 2 3; do bash $S/global_round.sh $R det1 det2 der1 con1; done
echo "== $(date +%H:%M) replication done"; python3 $S/opus_spend.py
