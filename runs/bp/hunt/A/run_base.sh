#!/bin/bash
# usage: run_base.sh LEAN_HOST SLOTS PAR [extra args]
cd ~/frontier-math/wake-sleep
export LEAN_REMOTE=$1 LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=$2
PAR=$3; shift 3
exec python3 scripts/analysis/hunt_A_screen.py base256 --arms bpbase5g0@8320,bpbase5g1@8321,bpbase2w@8301 --n 256 --stop-first --wave 64 --ids runs/bp/hunt/A/base_ids.txt --chunk 32 --par $PAR "$@"
