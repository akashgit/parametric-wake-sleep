#!/bin/bash
# usage: run_opus.sh STAGE LEAN_HOST SLOTS [extra args]
cd ~/frontier-math/wake-sleep
export LEAN_REMOTE=$2 LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=$3 OPUS_TAG=hunt_A_$1
S=$1; shift 3
exec python3 scripts/analysis/hunt_A_opus.py $S "$@"
