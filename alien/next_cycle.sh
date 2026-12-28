#!/bin/bash
# One more wake-sleep cycle on top of the best model so far (replay: the new mix = previous mix + new verified proofs).
#   bash next_cycle.sh K PREV_MODEL PREV_MIX SPLIT OPUS_CALLS
#   e.g. bash next_cycle.sh 3 c2_tselfopus ~/frontier-math/wake-sleep/runs/alien/thA/c2/tselfopus.jsonl practice3 50
# Needs the tunnel:  ssh -N -L 8311:localhost:8311 -L 8312:localhost:8312 wsp3.minic &
# Steps: serve PREV_MODEL (GPU 3) -> module wakes on SPLIT (8 samples) -> Opus on its failures (<= OPUS_CALLS calls,
# 6 theorems per call, 2 rounds) -> mix = PREV_MIX + module proofs + Opus proofs (1 per theorem; module first) and a
# textbook control with the generator's proofs of the same theorems -> train both from the base prover (GPU 3 / GPU 2)
# -> held-out tests.  Results: runs/alien/thA/cK/{mod,opus}_SPLIT.jsonl, mix_heldout*.jsonl, book_heldout*.jsonl
set -eu
K=$1; PREV=$2; PREVMIX=$3; SPLIT=$4; CALLS=$5
A=~/frontier-math/wake-sleep/alien; R=~/frontier-math/wake-sleep/runs/alien/thA; D=$R/c$K; mkdir -p $D
cd $A
ssh wsp3.minic "bash /scratch/alien/serve_alien.sh 3 8311 $PREV /scratch/alien/models/$PREV"
for i in $(seq 1 60); do curl -s localhost:8311/v1/models | grep -q $PREV && break; sleep 10; done
python3 lab.py prover $R $SPLIT $D/mod_$SPLIT.jsonl --url http://localhost:8311/v1 --model $PREV --n 8
ssh wsp3.minic "kill \$(cat /scratch/alien/serve_$PREV.pid)" || true
python3 -c "import json; json.dump([json.loads(l)['name'] for l in open('$D/mod_$SPLIT.jsonl') if not (json.loads(l)['ok'] or json.loads(l).get('ok_lenient'))], open('$D/failed.json','w'))"
if [ "$CALLS" -gt 0 ]; then
  python3 lab.py opus $R $SPLIT $D/opus_$SPLIT.jsonl --names $D/failed.json --batch 6 --rounds 2 --par 10 --max-calls $CALLS --shuffle
fi
touch $D/opus_$SPLIT.jsonl
python3 mix_data.py $D/mix.jsonl --base $PREVMIX --wake $D/mod_$SPLIT.jsonl $D/opus_$SPLIT.jsonl --per-thm 1
python3 mix_data.py $D/book.jsonl --base $PREVMIX --book-for $D/mod_$SPLIT.jsonl $D/opus_$SPLIT.jsonl
scp -q $D/mix.jsonl wsp3.minic:/scratch/alien/data/c${K}_mix.jsonl
scp -q $D/book.jsonl wsp3.minic:/scratch/alien/data/c${K}_book.jsonl
bash train_eval.sh c${K}_mix 3 8311 data/c${K}_mix.jsonl > $D/train_eval_mix.log 2>&1 &
bash train_eval.sh c${K}_book 2 8312 data/c${K}_book.jsonl > $D/train_eval_book.log 2>&1 &
wait
python3 analyze.py "c$K mix=$D/mix_heldout.jsonl" "c$K book=$D/book_heldout.jsonl"
