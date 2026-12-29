#!/bin/bash
# usage: stop_ports.sh PORT... : kill the vllm serve process listening on each port, wait for its GPU memory to free
for p in "$@"; do
  pid=$(ps -eo pid,args | awk -v p="--port $p" 'index($0, "vllm serve") && index($0, p) && !index($0, "awk") {print $1}' | head -1)
  [ -n "$pid" ] && kill $pid && echo "killed vllm on $p (pid $pid)"
done
sleep 25; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader
