#!/bin/bash
# job.sh GPU NAME METHOD PARAM [extra train args]   -> train, evaluate (no doc), GSM8K retention
G=$1; N=$2; METH=$3; PAR=$4; shift 4
cd ~/wsp/facts; export CUDA_VISIBLE_DEVICES=$G; PY=../.venv/bin/python; mkdir -p models res logs
[ -f res/$N.json ] && exit 0
$PY train_facts.py $METH $PAR models/$N ${WORLD:-world_s1.json} ${TEACH:-teacher_s1.json} "$@" > logs/$N.train.log 2>&1 || { echo "$N train failed"; exit 1; }
HF_HUB_OFFLINE=1 $PY eval_facts.py models/$N ${WORLD:-world_s1.json} res/$N.json > logs/$N.eval.log 2>&1
HF_HUB_OFFLINE=1 GPU_UTIL=0.35 $PY ../eval_math.py models/$N res/${N}_gsm.json --gsm8k --n 200 > logs/$N.gsm.log 2>&1
rm -rf models/$N/*.safetensors.tmp; echo "$N done"
