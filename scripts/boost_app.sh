#!/bin/bash
# Speed up the trained arm's practice in round R (it starts last, after training): serve bpc$R also on wsp5 GPU6/GPU7 (:8326/:8327,
# replacing the idle transfer servers) and run a second worker per app shard from the other end of the job list (--reverse;
# practice dedupes steps another process finished). Lean on wsp5 with BP_SLOTS=80: slots 56..79 are free of the round's processes.
# Equal attempts per step are unaffected (the analysis counts the first attempt per step).      bash boost_app.sh R
R=$1; W=~/frontier-math/wake-sleep; BP=$W/runs/bp; cd $W/proofcomp/rh; export LEAN_THREADS=2 LEAN_MEM=16000
served() { curl -s -m 10 localhost:$1/v1/models | grep -q "\"$2\""; }
echo "$(date +%H:%M) waiting for bpc$R on :8325 (the round script's wsp5 copy)"
until served 8325 bpc$R; do sleep 30; done
ssh wsp5.minic "for p in \$(pgrep -f 'vllm serve'); do tr '\0' '\n' < /proc/\$p/environ 2>/dev/null | grep -qxE 'CUDA_VISIBLE_DEVICES=(6|7)' && kill \$p; done; sleep 20; cd /scratch/bp && bash serve_bp.sh 6 8326 bpc$R run/clean/c$R 0.88 && bash serve_bp.sh 7 8327 bpc$R run/clean/c$R 0.88"
for i in $(seq 60); do served 8326 bpc$R && served 8327 bpc$R && break; sleep 20; done
served 8326 bpc$R && served 8327 bpc$R || { echo "ABORT: bpc$R not served on :8326/:8327"; exit 1; }
echo "$(date +%H:%M) bpc$R on :8326 and :8327; starting reverse workers"
for run in det1 det2 der1 con1; do a=$(cat $BP/clean/round${R}_$run.cyc)
  for i in 0 1 2; do port=$((8326 + i % 2))
    env LEAN_REMOTE=wsp5.minic BP_SLOTS=80 python3 bpteach.py $run practice $a --arm bpc$R@$port --n 16 --par 12 --solved-cycles $(seq -s, 0 $a | sed 's/,$//') --shard $i/3 --reverse >> $BP/$run/practice_$a.log 2>&1 &
  done
done; wait; echo "$(date +%H:%M) reverse workers done"
