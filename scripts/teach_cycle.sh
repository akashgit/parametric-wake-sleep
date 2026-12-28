#!/bin/bash
# One practice cycle of the teacher-apprentice experiment (docs/self_extension/LEAP.md).   bash teach_cycle.sh C
#  1. control: the FROZEN prover (wsp GPU0, port 8305, in parallel) gets 16 more samples on every step unsolved after cycles 0..C-1   (cycle 100+C)
#  2. sleep:   LoRA-train the base prover on all of the apprentice's verified step proofs from cycles 0..C-1 (wsp2 GPU 0)
#  3. wake:    the slept apprentice (bpapp$C) gets 16 samples on the same unsolved steps            (cycle C)
#  4. assemble ladders whose steps are now all proved; report.   The frozen server is restored at the end.
export LEAN_REMOTE=wsp2.minic BP_SLOTS=24 LEAN_THREADS=6 LEAN_MEM=16000   # apprentice Lean checks on wsp2 (24 at once: 5 OOM kills at 48+); control on wsp
set -u; C=$1; P=$((C-1)); RH=~/frontier-math/wake-sleep/proofcomp/rh; R=~/frontier-math/wake-sleep/runs/bp/det1; H=wsp2.minic
SC=$(seq -s, 0 $P | sed "s/,$//"); cd $RH
up() { for i in $(seq 90); do curl -s -m 5 localhost:8301/v1/models | grep -q "\"$1\"" && return 0; sleep 20; done; return 1; }
swap() {   # swap the model served on wsp2:8301 -> name $1 path $2 (run from a script file on wsp2 so pkill cannot match the caller)
  ssh $H "cat > /scratch/bp/swap.sh <<'X'
#!/bin/bash
for p in \$(pgrep -f 'vllm serve'); do kill \$p; done
for i in \$(seq 60); do m=\$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i 0); [ \$m -lt 3000 ] && break; sleep 5; done
cd /scratch/bp && bash serve_bp.sh 0 8301 \$1 \$2 0.85
X
bash /scratch/bp/swap.sh $1 $2"; up $1; }
echo "== cycle $C $(date +%H:%M) control: frozen (wsp GPU0, port 8305) on steps unsolved after cycles $SC, in parallel"
LEAN_REMOTE=wsp.minic BP_SLOTS=36 LEAN_THREADS=4 python3 bpteach.py det1 practice $((100+C)) --arm bpfrozenw@8305 --n 16 --par 16 --solved-cycles $SC >> $R/practice$((100+C)).log 2>&1 &
CTRL=$!
echo "== cycle $C $(date +%H:%M) sleep"
python3 bpteach.py det1 data $P
ssh $H "mkdir -p /scratch/bp/run/teach" && scp -q $R/teach_data_$P.jsonl $H:/scratch/bp/run/teach/data_$C.jsonl
ssh $H "cat > /scratch/bp/train_teach.sh <<'X'
#!/bin/bash
for p in \$(pgrep -f 'vllm serve'); do kill \$p; done
for i in \$(seq 60); do m=\$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i 0); [ \$m -lt 3000 ] && break; sleep 5; done
cd /scratch/bp && CUDA_VISIBLE_DEVICES=0 ~/wsp/.venv/bin/python train_bp.py models/DeepSeek-Prover-V2-7B run/teach/data_\$1.jsonl run/teach/m\$1 > run/teach/train_\$1.log 2>&1
tail -n 3 run/teach/train_\$1.log
X
bash /scratch/bp/train_teach.sh $C"
ssh $H "test -f /scratch/bp/run/teach/m$C/config.json" || { echo "training failed"; swap bpfrozen models/DeepSeek-Prover-V2-7B; exit 1; }
swap bpapp$C run/teach/m$C || { echo "serve failed"; exit 1; }
echo "== cycle $C $(date +%H:%M) wake: bpapp$C on the same unsolved steps"
python3 bpteach.py det1 practice $C --arm bpapp$C@8301 --n 16 --par 20 --solved-cycles $SC >> $R/practice$C.log 2>&1
wait $CTRL
LEAN_REMOTE=wsp.minic BP_SLOTS=36 python3 bpteach.py det1 assemble >> $R/assemble.log 2>&1
python3 /tmp/pc/miss/cycle_cmp.py $C
echo "== cycle $C $(date +%H:%M) done"; python3 bpteach.py det1 report
