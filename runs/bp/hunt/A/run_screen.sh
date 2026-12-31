#!/bin/bash
# usage: run_screen.sh TAG LEAN_HOST SLOTS PAR ARMS [extra args]   (generic screen launcher)
cd ~/frontier-math/wake-sleep
export LEAN_REMOTE=$2 LEAN_THREADS=2 LEAN_MEM=16000 BP_SLOTS=$3
TAG=$1; PAR=$4; ARMS=$5; shift 5
exec python3 scripts/analysis/hunt_A_screen.py $TAG --arms $ARMS --par $PAR --chunk 32 "$@"
