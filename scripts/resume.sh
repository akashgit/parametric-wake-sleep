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

# experiments: NAME | TASK | ARGS | needs skill server (port) or -
EXPS=(
  "frames3cap|frames|text --budget 4 --libcap 8000|-"
  "frames3capskill|frames|text --budget 4 --libcap 8000 --skill http://localhost:8102/v1,skill,2 --sleep-every 4|8102"
  "frames2c0|frames|c0 --budget 4|-"
  "frames2text|frames|text --budget 4|-"
)
unfinished() { [ ! -f "$RUNS/$1/$2/score.json" ]; }
running() { pgrep -f "rhrun.py .* $1 " >/dev/null; }

need_gpu=0
for e in "${EXPS[@]}"; do IFS='|' read -r n t a p <<< "$e"; unfinished $n $t && [ "$p" != "-" ] && need_gpu=1; done

# 2-3. GPU workspace, skill server, tunnel
if [ $need_gpu = 1 ]; then
  if ! $MINIC workspaces 2>/dev/null | grep -q "^wsp[[:space:]]*running"; then say "launching GPU workspace"; $MINIC launch wsp; fi
  # newest online-sleep model of frames3capskill (if any cycle finished), else the seed skills model
  M=$(ssh $GPU 'ls -d ~/wsp/pc/online/frames3capskill/c*/comb 2>/dev/null | sort -V | tail -1')
  [ -z "$M" ] && M=wsp/pc/skill/c1/comb
  M=${M#/home/*/}; M=${M#wsp/pc/}
  if pgrep -f online_sleep.py >/dev/null || ssh $GPU 'pgrep -f csleep_train >/dev/null'; then
    say "an online-sleep cycle is training; it will serve the new model itself"
  elif ! ssh $GPU 'curl -s localhost:8102/v1/models' | grep -q '"skill"'; then
    say "serving $M on GPU0:8102"
    ssh $GPU "cd ~/wsp/pc && (kill \$(cat serve_skill.pid) 2>/dev/null; bash serve.sh 0 8102 skill $M) < /dev/null > /dev/null 2>&1"
  fi
  pgrep -f "tun.sh $GPU 8102|tun.sh wsp.minic 8102" >/dev/null || { say "tunnel 8102"; nohup ~/bin/tun.sh $GPU 8102 >/dev/null 2>&1 & }
  pgrep -f online_sleep.py >/dev/null || for i in $(seq 1 30); do curl -s localhost:8102/v1/models | grep -q skill && break; sleep 10; done
fi

# 4. drivers
cd $RH
for e in "${EXPS[@]}"; do
  IFS='|' read -r n t a p <<< "$e"
  if ! unfinished $n $t; then say "$n: finished"; continue; fi
  if running $n; then say "$n: running"; continue; fi
  say "$n: relaunching"; SKILL_GPU=0 nohup python3 rhrun.py $TASKS/$t $n $a >> $LOG/$n.log 2>&1 &
done

# refresh the durable copy of scratch state
rsync -a --exclude 'sb-*' --exclude grh_sandbox_test --exclude locks --exclude '*.lean' /tmp/pc/ "$STATE/"
say "done. Progress: runs/proofcomp_rh/<run>/<task>/chunks.json ; logs in $LOG"
