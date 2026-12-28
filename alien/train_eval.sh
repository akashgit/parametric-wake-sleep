#!/bin/bash
# Train (optional) and evaluate one arm on wsp3, driven from the Mac.
#   bash train_eval.sh NAME GPU PORT [DATA_ON_WSP3]   e.g. bash train_eval.sh c2_tbook 2 8312 data/c2_tbook.jsonl
# Waits for an existing training of NAME to finish (or starts one if DATA is given and no model exists), serves the model,
# measures the module alone on heldout + heldout_deep (8 samples) into runs/alien/thA/<cycle>/NAME_*.jsonl, stops the server.
set -u
NAME=$1; GPU=$2; PORT=$3; DATA=${4:-}
R=~/frontier-math/wake-sleep/runs/alien/thA; A=~/frontier-math/wake-sleep/alien; C=${NAME%%_*}
mkdir -p $R/$C
if [ -n "$DATA" ] && ! ssh wsp3.minic "test -f /scratch/alien/models/$NAME/config.json"; then
  ssh wsp3.minic "cd /scratch/alien; CUDA_VISIBLE_DEVICES=$GPU nohup ~/wsp/.venv/bin/python train_bp.py /scratch/bp/models/DeepSeek-Prover-V2-7B $DATA models/$NAME --epochs 3 --bs 4 < /dev/null > train_$NAME.log 2>&1 & echo \$! > train_$NAME.pid"
fi
until ssh wsp3.minic "grep -q '^saved' /scratch/alien/train_$NAME.log"; do
  ssh wsp3.minic "kill -0 \$(cat /scratch/alien/train_$NAME.pid)" || { echo "training $NAME died"; exit 1; }
  sleep 60
done
ssh wsp3.minic "bash /scratch/alien/serve_alien.sh $GPU $PORT $NAME /scratch/alien/models/$NAME"
for i in $(seq 1 60); do curl -s localhost:$PORT/v1/models | grep -q $NAME && break; sleep 10; done
for S in heldout heldout_deep; do
  python3 $A/lab.py prover $R $S $R/$C/${NAME#*_}_$S.jsonl --url http://localhost:$PORT/v1 --model $NAME --n 8 > /dev/null
done
ssh wsp3.minic "kill \$(cat /scratch/alien/serve_$NAME.pid)"; sleep 15
python3 $A/lab.py report $R/$C/${NAME#*_}_heldout.jsonl $R/$C/${NAME#*_}_heldout_deep.jsonl
