#!/bin/bash
# usage: serve_when_done.sh HOST GPU PORT NAME [MODEL_DIR] [UTIL]  -- wait until /scratch/bp/MODEL_DIR (default run/pop/NAME) has a
# config.json (training finished and merged), serve it with serve_bp.sh on GPU:PORT, then wait until the Mac tunnel lists NAME.
H=$1; G=$2; P=$3; N=$4; MD=${5:-run/pop/$4}; U=${6:-0.85}; F=~/.config/minic/ssh_config
until timeout 30 ssh -F $F $H "test -f /scratch/bp/$MD/config.json && test -f /scratch/bp/$MD/tokenizer_config.json && ! pgrep -f '[t]rain_bp.py.*$MD' > /dev/null"; do sleep 60; done
sleep 30; timeout 60 ssh -F $F $H "bash /scratch/bp/serve_bp.sh $G $P $N $MD $U" < /dev/null
pgrep -f "tun.sh $H $P" > /dev/null || (nohup ~/bin/tun.sh $H $P > /dev/null 2>&1 &)
for i in $(seq 1 60); do curl -s -m 5 localhost:$P/v1/models | grep -q "\"$N\"" && { echo "$N served on $H GPU $G :$P $(date +%H:%M)"; exit 0; }; sleep 20; done
echo "FAILED to serve $N on $H :$P"; exit 1
