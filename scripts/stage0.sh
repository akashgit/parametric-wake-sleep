#!/bin/bash
# Stage 0 of a new problem set (replication): Opus ladders for the targets (if not yet), then cycle 0 with the FROZEN prover
# (16 samples per step, wsp3:8307) and, in parallel, the carry-over arm: the helper trained on S1 only (bpapp2 = det1 m2, wsp2:8301)
# on the same steps (cycle 300; counted in no arm). Then assemble (cycle-0 proofs are shared by all arms).     bash stage0.sh RUN
set -u; run=$1; RH=~/frontier-math/wake-sleep/proofcomp/rh; BP=~/frontier-math/wake-sleep/runs/bp; cd $RH
export LEAN_THREADS=2 LEAN_MEM=16000
[ -f $BP/$run/teach.jsonl ] || env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 OPUS_TAG=${run}_teach python3 bpteach.py $run teach --par 10 > $BP/$run/teach.log 2>&1
env LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 bpteach.py $run practice 0 --arm bpbase3@8307 --n 16 --par 12 --no-sub >> $BP/$run/practice0.log 2>&1 &
env LEAN_REMOTE=wsp.minic BP_SLOTS=24 python3 bpteach.py $run practice 300 --arm bpapp2@8301 --n 16 --par 12 --no-sub --solved-cycles 999 >> $BP/$run/practice300.log 2>&1 &
wait
env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run assemble --arm app >> $BP/$run/assemble.log 2>&1
python3 bpteach.py $run report | tail -n 8
