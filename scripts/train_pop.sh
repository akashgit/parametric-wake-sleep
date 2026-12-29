#!/bin/bash
# usage: train_pop.sh GPU DATA NAME SEED   (data and output under /scratch/bp/run/pop)
cd /scratch/bp && CUDA_VISIBLE_DEVICES=$1 nohup ~/wsp/.venv/bin/python train_bp.py models/DeepSeek-Prover-V2-7B run/pop/$2 run/pop/$3 --seed $4 > run/pop/train_$3.log 2>&1 < /dev/null &
echo "started $3 on GPU $1"
