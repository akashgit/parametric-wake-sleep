#!/bin/bash
# usage: e0_run.sh GPU LOG CMD...   run CMD on GPU in its own process group; when it ends (or fails), kill whatever it left behind
# (a vLLM EngineCore survives its parent's crash and keeps the GPU's memory).
G=$1; LOG=$2; shift 2
setsid bash -c "trap 'kill -- -\$\$ 2>/dev/null' EXIT; CUDA_VISIBLE_DEVICES=$G $* > $LOG 2>&1" < /dev/null > /dev/null 2>&1 &
echo "started on GPU $G: $LOG"
