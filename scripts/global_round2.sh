#!/bin/bash
# One global practice round of the clean replication, v2 (more GPUs and a second Lean node; docs/self_extension/STATE.md §0).
#     bash global_round2.sh R RUN1 RUN2 ...
# Helpers bpc$R ("clean": trained after the sorry-checker fix) are LoRA-trained from the base prover on every verified step proof the
# TRAINED arm has produced so far in all RUNs. Three INDEPENDENT arms practise their own unsolved steps (solved sets from own cycles):
#   app    trained helper bpc$R          cycle a (= last app cycle + 1)   solved cycles 0..a
#   frozen base prover                   cycle 100+a                      solved cycles 0,101..100+a
#   retr   base prover + the 4 most similar proofs of the helper's training data in the prompt ("text instead of weights"), cycle 200+a
# Then Opus re-plans the steps stuck for ANY arm (teach2 --arms), every arm practises the new sub-steps, each RUN is assembled per arm.
# Each arm has a list of servers NAME@PORT:LEANHOST; its steps are split over them by a stable hash (--shard i/k). Pass 1 runs every
# shard in parallel; pass 2 (retries infra failures) runs after it, unsharded, on the arm's first server.
# Lean: wsp, wsp2, wsp3 share one 160-CPU node (24 checks each); wsp5 has its own node (160 CPUs, 1.6 TB): 56 checks.
# The frozen and retrieval arms practise while the helper trains (they do not need it).
# Safe to re-run (cycle numbers fixed in runs/bp/clean/roundR_RUN.cyc; practice skips tried steps; teach2 skips answered steps;
# assemble skips proved ladders; training skipped when bpc$R is served on :8308).
set -u; R=$1; shift; RUNS="$@"
W=~/frontier-math/wake-sleep; RH=$W/proofcomp/rh; BP=$W/runs/bp; AN=$W/scripts/analysis; G=$BP/clean; H=wsp3.minic
RETR_RUNS=${RETR_RUNS:-"$RUNS"}
APP="bpc$R@8308:wsp3 bpc$R@8301:wsp2 bpc$R@8325:wsp5"
FROZEN="bpbase3@8307:wsp3 bpbase1@8306:wsp bpbase5g0@8320:wsp5 bpbase5g1@8321:wsp5"
RETR="bpfrozenw@8305:wsp bpbase5g2@8322:wsp5 bpbase5g3@8323:wsp5 bpbase5g4@8324:wsp5"
cd $RH; export LEAN_THREADS=2 LEAN_MEM=16000; mkdir -p $G; rm -f $G/round${R}_errors
log() { echo "== round $R $(date +%H:%M): $*"; }
die() { echo "ABORT round $R $(date +%H:%M): $*"; exit 1; }
tun() { pgrep -f "tun.sh $1 $2" >/dev/null || { nohup ~/bin/tun.sh $1 $2 >/dev/null 2>&1 & sleep 5; }; }
served() { curl -s -m 10 localhost:$1/v1/models | grep -q "\"$2\""; }
cyc() { python3 -c "import json; print(max([r['cycle'] for r in map(json.loads, open('$BP/$1/steps.jsonl')) if r['cycle'] < 100] or [0]))"; }
in_retr() { case " $RETR_RUNS " in *" $1 "*) return 0;; esac; return 1; }
csv() { seq -s, $1 $2 | sed 's/,$//'; }
slots() { [ $1 = wsp5 ] && echo 56 || echo 24; }
gpu_free() {   # remote snippet: stop the vLLM server on GPU $1 (found by its CUDA_VISIBLE_DEVICES; nvidia-smi shows worker pids), wait until empty
  echo "for p in \$(pgrep -f 'vllm serve'); do tr '\\0' '\\n' < /proc/\$p/environ 2>/dev/null | grep -qx CUDA_VISIBLE_DEVICES=$1 && kill \$p; done; for i in \$(seq 60); do [ \$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -i $1) -lt 3000 ] && break; sleep 5; done"; }

one() {        # one RUN CYCLE SOLVED NAME@PORT:LEANHOST [extra args]: one practice process; an abort is recorded and stops the round
  local run=$1 c=$2 sc=$3 srv=$4; shift 4; local host=${srv##*:}
  env LEAN_REMOTE=$host.minic BP_SLOTS=$(slots $host) python3 bpteach.py $run practice $c --arm ${srv%:*} --n 16 --par 12 --solved-cycles $sc "$@" >> $BP/$run/practice_$c.log 2>&1 \
    || echo "practice $run cycle $c (${srv%:*} $*) exited $?" >> $G/round${R}_errors
}
arm() {        # arm PASS RUN CYCLE SOLVED "SERVERS" [extra]: pass 1 = every server, its own shard; pass 2 = first server, all steps
  local pass=$1 run=$2 c=$3 sc=$4 servers=($5); shift 5; local k=${#servers[@]}
  if [ $pass = 1 ]; then for i in $(seq 0 $((k-1))); do one $run $c $sc ${servers[$i]} --shard $i/$k "$@" & done; wait
  else one $run $c $sc ${servers[0]} "$@"; fi
}
practice_arms() {   # practice_arms "app frozen retr": passes 1 and 2 of the given arms on every run
  local pass run a x
  for pass in 1 2; do
    for run in $RUNS; do
      a=$(cat $G/round${R}_$run.cyc)
      for x in $1; do case $x in
        app)    arm $pass $run $a $(csv 0 $a) "$APP" & ;;
        frozen) arm $pass $run $((100+a)) 0,$(csv 101 $((100+a))) "$FROZEN" & ;;
        retr)   in_retr $run && arm $pass $run $((200+a)) 0,$(csv 201 $((200+a))),$(csv 251 $((250+a))) "$RETR" --retrieve 4 --retrieve-data $D & ;;   # 25x: redo of voided leaked records (round 2)
      esac; done
    done; wait
  done
}
practice_all() { practice_arms "app frozen retr"; }

for p in 8320 8321 8322 8323 8324 8325 8326 8327; do tun wsp5.minic $p; done; tun wsp3.minic 8307; tun wsp3.minic 8308; tun wsp.minic 8305; tun wsp.minic 8306; tun wsp2.minic 8301
for s in $FROZEN $RETR; do np=${s%%:*}; port=${np##*@}; served $port ${np%@*} || die "${np%@*} not served on :$port"; done
for run in $RUNS; do f=$G/round${R}_$run.cyc; [ -f $f ] || echo $(( $(cyc $run) + 1 )) > $f; done
D=$G/data_$R.jsonl
if [ ! -s $D ]; then
  : > $D.tmp
  for run in $RUNS; do p=$(( $(cat $G/round${R}_$run.cyc) - 1 )); python3 bpteach.py $run data $p; cat $BP/$run/teach_data_$p.jsonl >> $D.tmp; done
  mv $D.tmp $D
fi
log "helper data: $(wc -l < $D) verified step proofs of the trained arm"
log "practice of the frozen and retrieval arms starts now (they do not need the helper)"
practice_arms "frozen retr" & EARLY=$!
if served 8308 bpc$R; then log "bpc$R already served on :8308, no training"
else
  ssh $H "mkdir -p /scratch/bp/run/clean" && scp -q $D $H:/scratch/bp/run/clean/data_$R.jsonl || die "copy of the data failed"
  ssh $H "$(gpu_free 1); cd /scratch/bp && CUDA_VISIBLE_DEVICES=1 ~/wsp/.venv/bin/python train_bp.py models/DeepSeek-Prover-V2-7B run/clean/data_$R.jsonl run/clean/c$R > run/clean/train_$R.log 2>&1; tail -n 2 run/clean/train_$R.log; test -f run/clean/c$R/config.json && bash serve_bp.sh 1 8308 bpc$R run/clean/c$R 0.85" || die "training failed"
  for i in $(seq 90); do served 8308 bpc$R && break; sleep 20; done
fi
served 8308 bpc$R || die "helper bpc$R not reachable on :8308 (tunnel or server)"
# copies of the helper (the bucket copy ~/data/bp_clean/cR is also the archive of every helper)
ssh $H "[ -f ~/data/bp_clean/c$R/config.json ] || { mkdir -p ~/data/bp_clean && rm -rf ~/data/bp_clean/c$R && cp -r /scratch/bp/run/clean/c$R ~/data/bp_clean/c$R; }" || die "copy of bpc$R to the bucket failed"
# the bucket is an rclone mount: other hosts see a new copy only after the upload and their directory cache (minutes), so wait for the full size
SZ=$(ssh $H "cd /scratch/bp/run/clean/c$R && ls -l | awk '{s+=\$5} END {print s}'")
for hg in wsp2:0:8301 wsp5:5:8325; do IFS=: read h g port <<< "$hg"
  served $port bpc$R && continue
  ssh $h.minic "for i in \$(seq 120); do [ \"\$(cd ~/data/bp_clean/c$R 2>/dev/null && ls -l | awk '{s+=\$5} END {print s}')\" = $SZ ] && break; sleep 15; done; mkdir -p /scratch/bp/run/clean && rm -rf /scratch/bp/run/clean/c$((R-1)) /scratch/bp/run/clean/c$R && cp -r ~/data/bp_clean/c$R /scratch/bp/run/clean/ && $(gpu_free $g) && cd /scratch/bp && bash serve_bp.sh $g $port bpc$R run/clean/c$R 0.88" || echo "ABORT round $R: serving bpc$R on $h failed" & CP="${CP:-} $!"
done; [ -n "${CP:-}" ] && wait $CP   # never a bare wait: it would also wait for the early practice
for port in 8301 8325; do for i in $(seq 90); do served $port bpc$R && break; sleep 20; done; served $port bpc$R || die "helper copy bpc$R not reachable on :$port"; done

health() {
  local args=""; for run in $RUNS; do a=$(cat $G/round${R}_$run.cyc); args="$args $run:$a $run:$((100+a))"; in_retr $run && args="$args $run:$((200+a))"; done
  python3 $AN/arm_health.py $BP $args || die "an arm proved nothing or mostly hit infra failures (see health lines)"
  [ -s $G/round${R}_errors ] && die "practice aborted: $(tr '\n' ' ' < $G/round${R}_errors)"
  return 0
}

log "practice of the trained arm"; practice_arms app; wait $EARLY; log "practice of all arms done"; health
log "teacher (re-plans steps stuck for any arm)"
for run in $RUNS; do arms=app,frozen; in_retr $run && arms=app,frozen,retr
  env LEAN_REMOTE=wsp5.minic BP_SLOTS=56 OPUS_TAG=${run}_teach2 python3 bpteach.py $run teach2 --max-left 2 --par 8 --arms $arms >> $BP/$run/teach2.log 2>&1 &
done; wait
log "practice of the new sub-steps"; practice_all; health
log "assemble"
for run in $RUNS; do
  for a in app frozen retr; do
    [ $a = retr ] && ! in_retr $run && continue
    env LEAN_REMOTE=wsp5.minic BP_SLOTS=56 python3 bpteach.py $run assemble --arm $a >> $BP/$run/assemble_$a.log 2>&1 &
  done
done; wait
log "strict audit of the new whole-theorem proofs"
for run in $RUNS; do env LEAN_REMOTE=wsp5.minic BP_SLOTS=56 python3 $AN/audit_system.py $run --par 6 >> $BP/$run/audit_system.log 2>&1 & done; wait
for run in $RUNS; do tail -n 1 $BP/$run/audit_system.log; done
for run in $RUNS; do a=$(cat $G/round${R}_$run.cyc); python3 $AN/cycle_cmp.py $a $run; python3 $AN/whole_cmp.py $run; done
log "done"; python3 $W/scripts/opus_spend.py | head -1
