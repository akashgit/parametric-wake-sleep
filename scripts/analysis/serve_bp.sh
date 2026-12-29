#!/bin/bash
# serve_bp.sh GPU PORT NAME MODEL_PATH : vLLM server for the blueprint wake-sleep provers (in /scratch/bp).
# Note: `cd X && cmd &` would background a subshell that holds the ssh session open and records the wrong pid.
G=$1; PORT=$2; NAME=$3; MP=$4; UTIL=${5:-0.88}
cd /scratch/bp || exit 1
CUDA_VISIBLE_DEVICES=$G nohup ~/wsp/.venv/bin/vllm serve $MP --served-model-name $NAME --port $PORT --max-model-len 16384 --gpu-memory-utilization $UTIL < /dev/null > serve_$NAME.log 2>&1 &
echo $! > /scratch/bp/serve_$NAME.pid
