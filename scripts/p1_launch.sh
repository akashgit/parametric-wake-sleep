#!/bin/bash
# usage: p1_launch.sh TAG N "MODELS" [extra args]  -- one protocol over all Lean hosts (wsp5 takes 3 of 6 shards)
cd ~/frontier-math/wake-sleep; TAG=$1; N=$2; M=$3; shift 3; mkdir -p runs/bp/p1/logs
export LEAN_THREADS=2 LEAN_MEM=16000
LEAN_REMOTE=wsp5.minic BP_SLOTS=72 python3 scripts/analysis/stuck_practice.py $TAG --models "$M" --n $N --shard 0,1,2/6 --par 8 "$@" > runs/bp/p1/logs/${TAG}_wsp5.log 2>&1 &
LEAN_REMOTE=wsp.minic  BP_SLOTS=24 python3 scripts/analysis/stuck_practice.py $TAG --models "$M" --n $N --shard 3/6 --par 4 "$@" > runs/bp/p1/logs/${TAG}_wsp.log 2>&1 &
LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 scripts/analysis/stuck_practice.py $TAG --models "$M" --n $N --shard 4/6 --par 4 "$@" > runs/bp/p1/logs/${TAG}_wsp2.log 2>&1 &
LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 scripts/analysis/stuck_practice.py $TAG --models "$M" --n $N --shard 5/6 --par 4 "$@" > runs/bp/p1/logs/${TAG}_wsp3.log 2>&1 &
wait; echo "$TAG done $(date +%H:%M)"
