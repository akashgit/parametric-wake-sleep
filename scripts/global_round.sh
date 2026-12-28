#!/bin/bash
# One global practice round of the replication (docs/self_extension/LEAP.md, "Replication plan").    bash global_round.sh R RUN1 RUN2 ...
# ONE helper keeps learning across all problem sets: it is LoRA-trained (from the base prover) on every verified step proof it has
# produced so far in all RUNs, then every RUN practises its unsolved steps with it (app cycle c+1) while the frozen prover gets the
# same 16 samples on the same steps (cycle 101+c). Then Opus re-plans stuck steps (teach2), both arms practise the new sub-steps,
# and each RUN is assembled per arm. Control 2 (text instead of weights): the frozen prover with the 4 most similar proofs of the
# same training data in its prompt (cycle 201+c, wsp:8305).  Helper: wsp3 GPU1, port 8308 (model run/global/gR).  Frozen: wsp3 GPU0 bpbase3 (port 8307).
set -u; R=$1; shift; RUNS="$@"; RH=~/frontier-math/wake-sleep/proofcomp/rh; BP=~/frontier-math/wake-sleep/runs/bp; H=wsp3.minic
cd $RH; export LEAN_THREADS=2 LEAN_MEM=16000
cyc() { python3 -c "import json,sys; print(max([r['cycle'] for r in map(json.loads, open('$BP/$1/steps.jsonl')) if r['cycle'] < 100] or [0]))"; }
echo "== round $R $(date +%H:%M): data from $RUNS"
: > /tmp/pc/global_data_$R.jsonl
for run in $RUNS; do c=$(cyc $run); python3 bpteach.py $run data $c; cat $BP/$run/teach_data_$c.jsonl >> /tmp/pc/global_data_$R.jsonl; done
wc -l < /tmp/pc/global_data_$R.jsonl
ssh $H "mkdir -p /scratch/bp/run/global" && scp -q /tmp/pc/global_data_$R.jsonl $H:/scratch/bp/run/global/data_$R.jsonl
ssh $H "cat > /scratch/bp/global_train.sh <<'X'
#!/bin/bash
# train on GPU1 and serve the result there as bpg\$1 on port 8308 (only the GPU1 server is stopped)
[ -f /scratch/bp/serve_bpgcur.pid ] && kill \$(cat /scratch/bp/serve_bpgcur.pid) 2>/dev/null
for i in \$(seq 60); do m=\$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i 1); [ \$m -lt 3000 ] && break; sleep 5; done
cd /scratch/bp && CUDA_VISIBLE_DEVICES=1 ~/wsp/.venv/bin/python train_bp.py models/DeepSeek-Prover-V2-7B run/global/data_\$1.jsonl run/global/g\$1 > run/global/train_\$1.log 2>&1
tail -n 2 run/global/train_\$1.log
test -f run/global/g\$1/config.json || exit 1
bash serve_bp.sh 1 8308 bpg\$1 run/global/g\$1 0.85; cp serve_bpg\$1.pid serve_bpgcur.pid
rm -rf run/global/g\$((\$1-1))     # disk: keep only the helper being served (its training data stays)
X
bash /scratch/bp/global_train.sh $R" || { echo "training failed"; exit 1; }
for i in $(seq 90); do curl -s -m 5 localhost:8308/v1/models | grep -q "\"bpg$R\"" && break; sleep 20; done
echo "== round $R $(date +%H:%M): practice"
prac() {   # prac RUN : app and frozen arms on the steps still unsolved by the app
  local run=$1 c=$(cyc $1); local sc=$(seq -s, 0 $c | sed "s/,$//")
  env LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 bpteach.py $run practice $((c+1)) --arm bpg$R@8308 --n 16 --par 12 --solved-cycles $sc >> $BP/$run/practice_g.log 2>&1 &
  env LEAN_REMOTE=wsp.minic BP_SLOTS=24 python3 bpteach.py $run practice $((101+c)) --arm bpbase3@8307 --n 16 --par 12 --solved-cycles $sc >> $BP/$run/practice_f.log 2>&1 &
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run practice $((201+c)) --arm bpfrozenw@8305 --n 16 --par 8 --solved-cycles $sc --retrieve 4 --retrieve-data /tmp/pc/global_data_$R.jsonl >> $BP/$run/practice_r.log 2>&1 &
  wait
}
for run in $RUNS; do prac $run & done; wait
echo "== round $R $(date +%H:%M): teacher"
for run in $RUNS; do env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 OPUS_TAG=${run}_teach2 python3 bpteach.py $run teach2 --max-left 2 --par 8 >> $BP/$run/teach2.log 2>&1 & done; wait
for run in $RUNS; do   # the new sub-ladder steps, same cycle numbers (practice skips what was tried)
  c=$(cyc $run); c=$((c-1)); sc=$(seq -s, 0 $c | sed "s/,$//")
  env LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 bpteach.py $run practice $((c+1)) --arm bpg$R@8308 --n 16 --par 12 --solved-cycles $sc >> $BP/$run/practice_g.log 2>&1 &
  env LEAN_REMOTE=wsp.minic BP_SLOTS=24 python3 bpteach.py $run practice $((101+c)) --arm bpbase3@8307 --n 16 --par 12 --solved-cycles $sc >> $BP/$run/practice_f.log 2>&1 &
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run practice $((201+c)) --arm bpfrozenw@8305 --n 16 --par 8 --solved-cycles $sc --retrieve 4 --retrieve-data /tmp/pc/global_data_$R.jsonl >> $BP/$run/practice_r.log 2>&1 &
done; wait
echo "== round $R $(date +%H:%M): assemble"
for run in $RUNS; do
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run assemble --arm app >> $BP/$run/assemble.log 2>&1
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run assemble --arm frozen >> $BP/$run/assemble_frozen.log 2>&1
  env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $run assemble --arm retr >> $BP/$run/assemble_retr.log 2>&1
  python3 /tmp/pc/miss/cycle_cmp.py $(cyc $run) $run; python3 /tmp/pc/miss/whole_cmp.py $run
done
echo "== round $R $(date +%H:%M) done"
