#!/bin/bash
# Serve a prover checkpoint with vLLM on wsp3 (GPUs 2/3 only).  usage: serve_alien.sh GPU PORT NAME MODEL_DIR
# Stop it with: kill $(cat /scratch/alien/serve_NAME.pid)   (never pkill vllm: other experiments share the box)
cd /scratch/alien
if [ -f serve_$3.pid ] && kill -0 $(cat serve_$3.pid) 2>/dev/null; then kill $(cat serve_$3.pid); sleep 10; fi
CUDA_VISIBLE_DEVICES=$1 nohup ~/wsp/.venv/bin/vllm serve $4 --served-model-name $3 --port $2 --max-model-len 8192 \
  --gpu-memory-utilization 0.85 < /dev/null > serve_$3.log 2>&1 &
echo $! > serve_$3.pid
