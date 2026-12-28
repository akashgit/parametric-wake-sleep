#!/bin/bash
# One-command resume for the parametric wake–sleep experiments. Idempotent: safe to run any time (after a reboot or not).
#   bash ~/frontier-math/wake-sleep/scripts/resume.sh
# 1. restore /tmp/pc (wiped by macOS on reboot) from the durable copy
# 2. make sure the GPU workspace is running
# 3. start model servers + ssh tunnels needed by unfinished experiments
# 4. relaunch any unfinished experiment driver that is not running (drivers are resume-safe: finished files are skipped)
set -u
REPO=~/frontier-math/wake-sleep; RH=$REPO/proofcomp/rh; RUNS=$REPO/runs/proofcomp_rh
TASKS=~/frontier-math/proofcomp/rh/tasks; STATE=~/frontier-math/wake-sleep-state/pc
GPU=gpu-host; MINIC=~/.local/bin/minic; LOG=/tmp/pc/logs
say() { echo "[resume] $*"; }

# 1. scratch state
mkdir -p /tmp/pc
if [ ! -f /tmp/pc/recog/index.json ]; then say "restoring /tmp/pc from $STATE"; rsync -a "$STATE/" /tmp/pc/; fi
mkdir -p $LOG

# experiments: NAME | TASK | ARGS | skill server "PORT:GPU:NAME" (online-sleep runs) or -
EXPS=(
  "frames3cap|frames|text --budget 4 --libcap 8000|-"
  "frames3capskill|frames|text --budget 4 --libcap 8000 --skill http://localhost:8102/v1,skill,2 --sleep-every 4|8102:0:skill"
  "frames3rag|frames|text --budget 4 --librag 8000|-"
  "frames3ragskill|frames|text --budget 4 --librag 8000 --skill http://localhost:8104/v1,skillr,2 --sleep-every 4|8104:1:skillr"
  "frames2c0|frames|c0 --budget 4|-"
  "frames2text|frames|text --budget 4|-"
)
unfinished() { [ ! -f "$RUNS/$1/$2/score.json" ]; }
running() { pgrep -f "rhrun.py .* $1 " >/dev/null; }

# 2-3. GPU workspace, per-run skill server (newest finished online-sleep cycle of that run), tunnel
for e in "${EXPS[@]}"; do
  IFS='|' read -r n t a srv <<< "$e"; { unfinished $n $t && [ "$srv" != "-" ]; } || continue
  IFS=':' read -r port gpu name <<< "$srv"
  if ! $MINIC workspaces 2>/dev/null | grep -q "^wsp[[:space:]]*running"; then say "launching GPU workspace"; $MINIC launch wsp; fi
  if pgrep -f "online_sleep.py $n " >/dev/null || ssh $GPU "pgrep -f '[c]sleep_train.py .*online/$n/' >/dev/null"; then   # [c]: don't match this ssh's own shell
    say "$n: an online-sleep cycle is training; it will serve the new model itself"
  elif ! ssh $GPU "curl -s localhost:$port/v1/models" | grep -q "\"$name\""; then
    M=$(ssh $GPU "ls -d ~/wsp/pc/online/$n/c*/comb 2>/dev/null | sort -V | tail -1"); [ -z "$M" ] && M=skill/c1/comb
    say "$n: serving $M on GPU$gpu:$port"
    ssh $GPU "cd ~/wsp/pc && (kill \$(cat serve_$name.pid) 2>/dev/null; bash serve.sh $gpu $port $name $M) < /dev/null > /dev/null 2>&1"
  fi
  lsof -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1 || { say "tunnel $port"; nohup ~/bin/tun.sh $GPU $port >/dev/null 2>&1 & }
  pgrep -f "online_sleep.py $n " >/dev/null || for i in $(seq 1 30); do curl -s localhost:$port/v1/models | grep -q "\"$name\"" && break; sleep 10; done
done

# 3b. remote Lean (all Lean builds/compiles run on the minicloud workspace when the switch file names a host; see subtree.py).
#     /scratch there is node-local, so after a node move the base project must be rebuilt (~minutes on 160 cores).
SW=~/frontier-math/wake-sleep-state/lean_remote
if [ -s $SW ]; then
  if ! $MINIC workspaces 2>/dev/null | grep -q "^wsp[[:space:]]*running"; then say "launching GPU workspace"; $MINIC launch wsp; fi
  if ! ssh $(cat $SW) 'test -f /scratch/lean/grh/.built'; then say "remote Lean: setting up on $(cat $SW)"; bash $REPO/scripts/wsp_lean_setup.sh $(cat $SW) >> $LOG/wsp_lean_setup.log 2>&1; fi
fi

# 4. drivers
cd $RH
for e in "${EXPS[@]}"; do
  IFS='|' read -r n t a srv <<< "$e"
  if ! unfinished $n $t; then say "$n: finished"; continue; fi
  if running $n; then say "$n: running"; continue; fi
  g=0; [ "$srv" != "-" ] && g=$(echo $srv | cut -d: -f2)
  say "$n: relaunching"; SKILL_GPU=$g nohup python3 rhrun.py $TASKS/$t $n $a >> $LOG/$n.log 2>&1 &
done

# H13-lite quick test (dream rewrites of frames1 outputs by the Frames-held-out skills model on GPU1:8103); resume-safe
if [ ! -f ~/frontier-math/wake-sleep-state/fq/text_r3/score.json ] || [ ! -f ~/frontier-math/wake-sleep-state/fq/c0_r3/score.json ]; then
  if pgrep -f "fq_dream.sh" >/dev/null; then say "fq_dream: running"
  else
    if ! ssh $GPU 'curl -s localhost:8103/v1/models' | grep -q skillh; then say "serving skillh on GPU1:8103"; ssh $GPU "cd ~/wsp/pc && bash serve.sh 1 8103 skillh skill_h/c1/comb < /dev/null > /dev/null 2>&1"; fi
    say "fq_dream: relaunching"; nohup bash $REPO/scripts/fq_dream.sh 3 >> $LOG/fq_dream.log 2>&1 &
  fi
fi

# refresh the durable copy of scratch state
rsync -a --exclude 'sb-*' --exclude 'ssh-*' --exclude grh_sandbox_test --exclude locks --exclude '*.lean' /tmp/pc/ "$STATE/"
say "done. Progress: runs/proofcomp_rh/<run>/<task>/chunks.json ; logs in $LOG"
