#!/bin/bash
# Clean cycle 0 (base prover, main ladder steps only) after bug 11.
# Base prover on 5 GPUs: wsp3 GPU0 :8307 / GPU1 :8309, wsp GPU0 :8305 / GPU1 :8306, wsp2 :8301. det1 (largest) in 2 shards (stable hash).
# Pass 1 everywhere in parallel; pass 2 (retries infra failures) only after every pass-1 process is done, unsharded.
W=~/frontier-math/wake-sleep; cd $W/proofcomp/rh; export LEAN_THREADS=2 LEAN_MEM=16000
p0() { env LEAN_REMOTE=$3 BP_SLOTS=24 python3 bpteach.py $1 practice 0 --arm $2 --n 16 --par 12 --solved-cycles 0 --no-sub ${4:-} >> $W/runs/bp/$1/practice_0_clean.log 2>&1; echo "$1 ${4:-} c0 pass done $(date +%H:%M) rc $?"; }
p0 det1 bpbase3@8307 wsp3.minic "--shard 0/2" & p0 det1 bpbase2@8301 wsp2.minic "--shard 1/2" &
p0 det2 bpfrozenw@8305 wsp.minic & p0 der1 bpbase1@8306 wsp2.minic & p0 con1 bpbase4@8309 wsp3.minic & wait
p0 det1 bpbase3@8307 wsp3.minic & p0 det2 bpfrozenw@8305 wsp.minic & p0 der1 bpbase1@8306 wsp2.minic & p0 con1 bpbase4@8309 wsp3.minic & wait
python3 $W/scripts/analysis/arm_health.py $W/runs/bp det1:0 det2:0 der1:0 con1:0
