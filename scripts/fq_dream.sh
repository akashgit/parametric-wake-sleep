#!/bin/bash
# H13-lite quick test (resume-safe): the Frames-held-out skills model (skill_h/c1/comb, served as "skillh" on GPU1:8103)
# rewrites frames1c0's output on Frames files 12-22 (arm c0) and frames1text's output (arm text, control), ROUNDS dream rounds each.
#   bash ~/frontier-math/wake-sleep/scripts/fq_dream.sh [ROUNDS=3]
# Rounds with OUT/score.json are skipped; round r+1 starts from round r's output; the sandbox holds the round's input state built.
set -u
ROUNDS=${1:-3}
REPO=~/frontier-math/wake-sleep; RH=$REPO/proofcomp/rh; RUNS=$REPO/runs/proofcomp_rh
FQ=~/frontier-math/wake-sleep-state/fq   # durable (/tmp/pc is wiped on reboot); sandboxes stay in /tmp/pc and are rebuilt
TASK=~/frontier-math/proofcomp/rh/tasks/frames; GRH=~/frontier-math/proofcomp/rh/grh-lean/grh
FILES=$(cat /tmp/pc/frames_hold.txt)
lsof -iTCP:8103 -sTCP:LISTEN >/dev/null 2>&1 || { nohup ~/bin/tun.sh gpu-host 8103 >/dev/null 2>&1 & sleep 5; }
for i in $(seq 1 30); do curl -s localhost:8103/v1/models | grep -q skillh && break; sleep 10; done
cd $RH
arm() {
  a=$1; src=$2; st=$FQ/start_$a; sb=/tmp/pc/sb-fq-$a
  if [ -z "$(find $st -name '*.lean' 2>/dev/null | head -1)" ]; then mkdir -p $st; tar xzf $RUNS/$src/frames/final_src.tar.gz -C $st; fi
  prev=$st
  for r in $(seq 1 $ROUNDS); do
    out=$FQ/${a}_r$r
    if [ -f $out/score.json ]; then prev=$out/state; continue; fi
    # build this round's input state in the sandbox (a no-op rebuild if it is already there); remote Lean when the switch is on
    if [ -s ~/frontier-math/wake-sleep-state/lean_remote ]; then mkdir -p $sb; else [ -d $sb/src ] || cp -cR $GRH $sb; fi
    python3 subtree.py check $TASK $sb $prev --json | python3 -c 'import json,sys; sys.exit(0 if json.load(sys.stdin)["ok"] else 1)' \
      || { echo "[fq] $a r$r: input state does not build"; return 1; }
    python3 dream.py $TASK $prev $sb $out --files $FILES --url http://localhost:8103/v1 --model skillh --k 4 --mode shorten --par 6 > $FQ/${a}_r$r.out 2>&1
    python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["ok"] else 1)' $out/score.json 2>/dev/null || { echo "[fq] $a r$r failed (see $FQ/${a}_r$r.out)"; return 1; }
    prev=$out/state
  done
}
mkdir -p $FQ
arm c0 frames1c0 & arm text frames1text & wait
