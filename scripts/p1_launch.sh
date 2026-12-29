#!/bin/bash
# usage: p1_launch.sh TAG N "MODELS" [extra args]  -- one protocol over all Lean hosts, 9 stable-hash shards:
# wsp5 (own node) 0-2, wsp6 (own node) 3-5, wsp / wsp2 / wsp3 (sharing one node) 6 / 7 / 8
cd ~/frontier-math/wake-sleep; TAG=$1; N=$2; M=$3; shift 3; mkdir -p runs/bp/p1/logs
export LEAN_THREADS=2 LEAN_MEM=16000
run() { h=$1; sl=$2; sh=$3; pa=$4; shift 4; LEAN_REMOTE=$h.minic BP_SLOTS=$sl python3 scripts/analysis/stuck_practice.py $TAG --models "$M" --n $N --shard $sh/9 --par $pa "$@" > runs/bp/p1/logs/${TAG}_$h.log 2>&1; }
run wsp5 72 0,1,2 8 "$@" &
run wsp6 64 3,4,5 8 "$@" &
run wsp 24 6 4 "$@" &
run wsp2 24 7 4 "$@" &
run wsp3 24 8 4 "$@" &
wait; echo "$TAG done $(date +%H:%M)"
