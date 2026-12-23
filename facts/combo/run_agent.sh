#!/bin/sh
# Combination run: Opus combines direct construction with gradients; three-way ablation.   facts/combo/run_agent.sh NAME
set -eu
NAME="$1"; ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; F="$ROOT/facts"; WF=world_s3x2.json
RUN="$ROOT/runs/facts_combo/$NAME"; WS="$HOME/agent-ws/fcombo-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$F/combo/BRIEF.md" "$WS/"
ssh gpu-host 'cd ~/wsp && [ -d cagent ] && mv cagent cagent_prev_$(date +%s); mkdir -p cagent/prior ~/bin'
scp -q "$F/combo/cq" gpu-host:bin/cq
scp -q "$F/agent/world_agent_s3x2.json" gpu-host:wsp/cagent/world.json
scp -q "$F/agent/world_stripped.py" gpu-host:wsp/cagent/world.py
scp -q "$F/eval_facts.py" "$F/train_facts.py" "$F/teacher_gen.py" gpu-host:wsp/cagent/
G="$ROOT/runs/facts_agent/opus-2-s2/workspace"; C="$ROOT/runs/facts_edit/opus-1/workspace"
scp -q "$G/report.md" gpu-host:wsp/cagent/prior/gradient_report.md; scp -q -r "$G/scripts" gpu-host:wsp/cagent/prior/gradient_scripts
scp -q "$C/report.md" gpu-host:wsp/cagent/prior/construction_report.md; scp -q -r "$C/scripts" gpu-host:wsp/cagent/prior/construction_scripts
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model opus --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host cq:*)" "Read" "Write" "Edit" "Bash(cat:*)" "Bash(ls:*)" < /dev/null ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host 'cd ~/wsp/cagent && tar czf - --exclude="final_*" --exclude="*.safetensors" --exclude="*.npz" --exclude="*.pt" --exclude="*.npy" .' > "$RUN/remote_cagent_small.tgz" || true
scp -q "$F/$WF" gpu-host:wsp/facts/$WF
for M in construct grad combined; do
  ssh gpu-host "cd ~/wsp/facts && P=../cagent/final_$M && [ -d \$P ] && { HF_HUB_OFFLINE=1 ../.venv/bin/python eval_facts.py \$P $WF res/combo_${NAME}_$M.json > /dev/null 2>&1; python3 rescore.py $WF res/combo_${NAME}_$M.json | tail -1; HF_HUB_OFFLINE=1 GPU_UTIL=0.35 ../.venv/bin/python ../eval_math.py \$P res/combo_${NAME}_${M}_gsm.json --gsm8k --n 200 > /dev/null 2>&1; python3 -c \"import json;print('$M gsm', json.load(open('res/combo_${NAME}_${M}_gsm.json'))['summary']['accuracy'])\"; HF_HUB_OFFLINE=1 ../.venv/bin/python facts_chain_eval.py $WF res/fc_combo_${NAME}_$M.json \$P 2>/dev/null | grep -E ' (new|both) '; } || echo '$M missing'" | tee -a "$RUN/result.txt"
done
ssh gpu-host "cd ~/wsp/facts && HF_HUB_OFFLINE=1 ../.venv/bin/python facts_chain_eval.py $WF res/fc_base_s3x2.json Qwen/Qwen3.5-0.8B 2>/dev/null | grep -E ' (new|both) '" | sed 's/^/base /' | tee -a "$RUN/result.txt"
