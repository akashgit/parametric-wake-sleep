#!/bin/bash
# usage: e0_serve.sh GPU PORT BASE SERVED_NAME [ADAPTER_NAME=DIR ...]   vLLM server for E0: BASE served as SERVED_NAME, every LoRA
# adapter addressable by its name (requests with model=ADAPTER_NAME). Log: /scratch/bp/e0/serve_PORT.log
G=$1; P=$2; BASE=$3; NAME=$4; shift 4; cd /scratch/bp
LORA=""; [ $# -gt 0 ] && LORA="--enable-lora --max-lora-rank 16 --max-loras 16 --max-cpu-loras ${MAX_CPU_LORAS:-64} --lora-modules $*"
CUDA_VISIBLE_DEVICES=$G setsid nohup ~/wsp/.venv/bin/vllm serve $BASE --served-model-name $NAME --port $P --max-model-len 16384 \
  --gpu-memory-utilization 0.88 $LORA < /dev/null > /scratch/bp/e0/serve_$P.log 2>&1 &
echo "serving $NAME + $# adapters on GPU $G :$P"
