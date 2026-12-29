#!/bin/bash
# Clean redo after bug 11 (docs/self_extension/STATE.md §0), after scripts/clean_c0.sh and the audits (audit_opus_ladders.py) are done.
#   1. apply the Opus-baseline and ladder verdicts (fix_ladders_opus.py --apply --repair: fake Opus passes get their missing round;
#      ladders whose assembly used `sorry` are removed);
#   2. teach: ladders for removed ladders and new targets (<= 2 Opus calls each, high effort);
#   3. cycle 0 (base prover) on their steps;
#   4. global rounds FIRST..3 (scripts/global_round.sh).                       bash redo_clean.sh [FIRST_ROUND=1]
set -u; W=~/frontier-math/wake-sleep; RH=$W/proofcomp/rh; BP=$W/runs/bp; AN=$W/scripts/analysis; RUNS="det1 det2 der1 con1"; F=${1:-1}
cd $RH; export LEAN_THREADS=2 LEAN_MEM=16000
if [ $F -le 1 ]; then
  echo "== $(date +%H:%M) apply audit verdicts"
  for r in $RUNS; do env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 $AN/fix_ladders_opus.py $r --apply --repair || exit 1; done
  echo "== $(date +%H:%M) teach (new targets, removed ladders)"
  for r in $RUNS; do env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 OPUS_TAG=${r}_teach_fix11 python3 bpteach.py $r teach --par 8 >> $BP/$r/teach_fix11.log 2>&1 & done; wait
  for r in $RUNS; do python3 bpteach.py $r report | head -1; done
  echo "== $(date +%H:%M) cycle 0 for new ladders"
  for r in $RUNS; do env LEAN_REMOTE=wsp3.minic BP_SLOTS=24 python3 bpteach.py $r practice 0 --arm bpbase3@8307 --n 16 --par 12 --solved-cycles 0 --no-sub >> $BP/$r/practice_0_clean.log 2>&1 & done; wait
  python3 $AN/arm_health.py $BP det1:0 det2:0 der1:0 con1:0 || { echo "ABORT: cycle 0 unhealthy"; exit 1; }
  echo "== $(date +%H:%M) assemble round 0 (cycle 0 proofs only, the same for every arm)"
  for r in $RUNS; do for arm in app frozen retr; do env LEAN_REMOTE=wsp2.minic BP_SLOTS=24 python3 bpteach.py $r assemble --arm $arm >> $BP/$r/assemble_$arm.log 2>&1 & done; done; wait
  for r in $RUNS; do python3 $AN/whole_cmp.py $r; done
fi
for R in $(seq $F 3); do bash $W/scripts/global_round.sh $R $RUNS || { echo "ABORT in round $R"; exit 1; }; done
echo "== $(date +%H:%M) clean redo done"; python3 $W/scripts/opus_spend.py | head -1
