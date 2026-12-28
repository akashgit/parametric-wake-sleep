#!/bin/bash
# Opus-effort pilot (budget: Opus is the scarce resource). The same 30 random targets (seed 0) taught at a lower effort, then the
# base prover practises the new ladders exactly as in cycle 0 (16 samples per step). Compare with the xhigh ladders on the same 30:
# valid-ladder rate, $ per ladder (runs/opus_ledger.jsonl), steps proved, ladders fully proved.      bash effort_pilot.sh EFFORT
set -u; E=$1; RH=~/frontier-math/wake-sleep/proofcomp/rh; R=~/frontier-math/wake-sleep/runs/bp/det1; cd $RH
export LEAN_REMOTE=wsp.minic BP_SLOTS=36 LEAN_THREADS=4 LEAN_MEM=16000
OPUS_EFFORT=$E OPUS_TAG=pilot_$E python3 bpteach.py det1 teach --teach-file teach_$E.jsonl --sample 30 --seed 0 --par 10 > $R/teach_$E.log 2>&1
python3 bpteach.py det1 practice 0 --arm bpfrozenw@8305 --n 16 --par 8 --no-sub --teach-file teach_$E.jsonl --steps-file steps_$E.jsonl > $R/practice_$E.log 2>&1
python3 /tmp/pc/miss/effort_cmp.py $E
