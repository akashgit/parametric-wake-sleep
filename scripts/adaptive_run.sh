#!/bin/bash
# Adaptive practice protocol, rounds FROM..TO for experiment NAME (scripts/analysis/adaptive.py; HANDOFF §2 P4).
#   bash scripts/adaptive_run.sh NAME FROM TO
# Per round: Opus coaches (A's curriculum) -> practice A (wsp5), B (rhbuild), C (wsp6), E (wsp3 + wsp) -> solve -> training data ->
# LoRA adapters A_R, B_R on wsp6 GPUs 5 / 7 -> adapter servers :8340-8343 (wsp6 GPUs 0,1,3,4; every server has every adapter).
# Round 1: A uses plain bpc3; B and C are copies of A (identical model and lemmas).
set -u
NAME=$1; FROM=$2; TO=$3
cd ~/frontier-math/wake-sleep; F=~/.config/minic/ssh_config; A=scripts/analysis/adaptive.py; L=runs/bp/adapt/$NAME/logs; mkdir -p $L
export LEAN_THREADS=2 LEAN_MEM=16000 OPUS_TAG=adaptive_$NAME
PLAIN="bpc3@8325,bpc3@8308,bpc3@8301,bpc3@8332,bpc3@8336"
log() { echo "$(date +%H:%M) $*" | tee -a $L/driver.log; }
CM="-o ControlMaster=auto -o ControlPath=/tmp/pc/cm-drv-%h -o ControlPersist=900"   # one multiplexed connection (gateway rate limit)
rcp() { local i; for i in 1 2 3 4 5 6; do scp -q -F $F $CM "$1" "$2" && return 0; sleep $((i * 20)); done; return 1; }
rsh() {        # ssh to wsp6, retried with backoff (the minic gateway rate-limits bursts of connections: exit 255)
  local i rc; for i in 1 2 3 4 5 6; do timeout ${2:-120} ssh -F $F $CM wsp6.minic "$1" < /dev/null; rc=$?; [ $rc -ne 255 ] && return $rc; sleep $((i * 20)); done; return $rc
}
model_for() {   # arm round -> the arm's adapter from the previous round, read from the adapter servers (no ssh); plain bpc3 in round 1
  local k=$(( $2 - 1 )) i
  [ $k -lt 1 ] && { echo bpc3; return; }
  for i in $(seq 30); do curl -s -m 10 localhost:8340/v1/models | grep -q "\"$1_$k\"" && { echo "$1_$k"; return; }; sleep 20; done
  echo MISSING
}
servers_for() { [ "$1" = bpc3 ] && echo $PLAIN || echo "$1@8340,$1@8341,$1@8342,$1@8343"; }

for R in $(seq $FROM $TO); do
  log "=== round $R: coach"
  LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 $A $NAME coach --round $R --par 12 >> $L/coach_$R.log 2>&1
  MA=$(model_for A $R); MB=$(model_for B $R); log "round $R: A uses $MA, B uses $MB"
  if [ $MA = MISSING ] || [ $MB = MISSING ]; then log "ABORT round $R: adapter from round $((R - 1)) is not served on :8340"; exit 3; fi
  LEAN_REMOTE=wsp5.minic BP_SLOTS=72 python3 $A $NAME practice --round $R --arm A --models $(servers_for $MA) --par 30 >> $L/practice_A_$R.log 2>&1 &
  LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 $A $NAME practice --round $R --arm E --models $PLAIN --shard 0/2 --par 10 >> $L/practice_E_$R.log 2>&1 &
  LEAN_REMOTE=wsp.minic BP_SLOTS=24 python3 $A $NAME practice --round $R --arm E --models $PLAIN --shard 1/2 --par 10 >> $L/practice_E_$R.log 2>&1 &
  if [ $R -gt 1 ]; then
    LEAN_REMOTE=rhbuild.minic BP_SLOTS=32 python3 $A $NAME practice --round $R --arm B --models $(servers_for $MB) --par 14 >> $L/practice_B_$R.log 2>&1 &
    LEAN_REMOTE=wsp6.minic BP_SLOTS=64 python3 $A $NAME practice --round $R --arm C --models $PLAIN --par 26 >> $L/practice_C_$R.log 2>&1 &
  fi
  wait
  if [ $R -eq 1 ]; then python3 $A $NAME copy --round 1 --arm B >> $L/driver.log; python3 $A $NAME copy --round 1 --arm C >> $L/driver.log; fi
  log "round $R: practice done; solving"
  for arm in A B C E; do LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 $A $NAME solve --round $R --arm $arm >> $L/solve_$R.log 2>&1 & done; wait
  grep -h "SOLVED\|solved so far" $L/solve_$R.log | tee -a $L/driver.log
  [ $R -eq $TO ] && break
  log "round $R: training adapters"
  for arm in A B; do
    python3 $A $NAME data --round $R --arm $arm >> $L/driver.log
    rcp runs/bp/adapt/$NAME/data/${arm}_$R.jsonl wsp6.minic:/scratch/bp/adapt/$NAME/data/ || { log "ABORT: cannot copy ${arm}_$R training data"; exit 4; }
  done
  rsh "cd /scratch/bp && for x in A:5 B:7; do a=\${x%%:*}; g=\${x##*:}; [ -s adapt/$NAME/data/\${a}_$R.jsonl ] || continue; CUDA_VISIBLE_DEVICES=\$g nohup ~/wsp/.venv/bin/python train_ttt.py run/clean/c3 adapt/$NAME/data adapt/$NAME/adapters --files \${a}_$R --epochs 4 --min-steps 30 > adapt/$NAME/train_\${a}_$R.log 2>&1 < /dev/null & done; sleep 2; echo started"
  for i in $(seq 120); do
    sleep 30
    rsh "cd /scratch/bp/adapt/$NAME && for a in A B; do [ -s data/\${a}_$R.jsonl ] || continue; grep -q 'TTT DONE' train_\${a}_$R.log 2>/dev/null || exit 1; done; exit 0" 60 && break
  done
  rsh "tail -n 2 /scratch/bp/adapt/$NAME/train_A_$R.log /scratch/bp/adapt/$NAME/train_B_$R.log" 60 | tee -a $L/driver.log
  log "round $R: restarting adapter servers"
  rsh "cd /scratch/bp && bash stop_ports.sh 8340 8341 8342 8343 > /dev/null 2>&1; sleep 20; for x in 0:8340 1:8341 3:8342 4:8343; do bash serve_ttt.sh \${x%%:*} \${x##*:} adapt/$NAME/adapters; done" 180 | tee -a $L/driver.log
  # one tunnel loop per port, ever: a second loop cannot bind the port and retries every 3 s through the minic gateway forever,
  # which is what triggered the gateway's rate limit on 30 Dec (3 extra loops per port by round 4)
  for p in 8340 8341 8342 8343; do pgrep -f "tun.sh wsp6.minic $p" > /dev/null || (nohup ~/bin/tun.sh wsp6.minic $p > /dev/null 2>&1 &); done
  NA=$(model_for A $((R + 1))); for i in $(seq 60); do
    ok=1; for p in 8340 8341 8342 8343; do curl -s -m 5 localhost:$p/v1/models | grep -q "\"$NA\"" || ok=0; done
    [ $ok = 1 ] && break; sleep 20
  done
  log "round $R: adapter servers up ($NA)"
done
log "=== DONE rounds $FROM-$TO"
python3 $A $NAME report | tee -a $L/driver.log
