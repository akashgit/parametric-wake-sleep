#!/bin/bash
# usage: serve_ttt.sh GPU PORT ADAPTER_DIR : bpc3 (run/clean/c3) with every per-file LoRA adapter in ADAPTER_DIR, served as "bpc3"
# (requests with model=FILEID use that file's adapter)
G=$1; P=$2; AD=$3; cd /scratch/bp
MODS=$(for d in $AD/*/; do d=${d%/}; [ -f $d/adapter_config.json ] && echo -n "$(basename $d)=$d "; done)
CUDA_VISIBLE_DEVICES=$G nohup ~/wsp/.venv/bin/vllm serve run/clean/c3 --served-model-name bpc3 --port $P --max-model-len 16384 \
  --gpu-memory-utilization 0.88 --enable-lora --max-lora-rank 16 --max-loras 32 --max-cpu-loras 64 --lora-modules $MODS \
  < /dev/null > serve_ttt_$P.log 2>&1 &
echo "serving $(echo $MODS | wc -w) adapters on GPU $G :$P"
