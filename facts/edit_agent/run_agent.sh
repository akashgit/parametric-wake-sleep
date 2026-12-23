#!/bin/sh
# Gradient-free knowledge editing: Opus writes the facts document into Qwen's weights.   facts/edit_agent/run_agent.sh NAME [world: s1|s2]
set -eu
NAME="$1"; W="${2:-s1}"; ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; F="$ROOT/facts"
RUN="$ROOT/runs/facts_edit/$NAME"; WS="$HOME/agent-ws/fedit-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$F/edit_agent/BRIEF.md" "$WS/"
ssh gpu-host 'rm -rf ~/wsp/kagent && mkdir -p ~/wsp/kagent'
if [ "$W" = s1 ]; then scp -q "$F/agent/world_agent.json" gpu-host:wsp/kagent/world.json; else scp -q "$F/agent/world_agent_s2.json" gpu-host:wsp/kagent/world.json; fi
scp -q "$F/agent/world_stripped.py" gpu-host:wsp/kagent/world.py; scp -q "$F/eval_facts.py" gpu-host:wsp/kagent/
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model opus --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host kq:*)" "Read" "Write" "Edit" "Bash(cat:*)" "Bash(ls:*)" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host 'cd ~/wsp && tar czf - --exclude="*.npz" --exclude="*.npy" --exclude="*.pt" --exclude="*.safetensors" kagent' > "$RUN/remote_kagent_small.tgz"
FE=$(head -1 "$WS/FINAL.txt" 2>/dev/null | tr -d ' \n'); echo "final edit: ${FE:-NONE}"
[ -n "$FE" ] && ssh gpu-host "cd ~/wsp/facts && HF_HUB_OFFLINE=1 ../.venv/bin/python eval_facts.py ../edits/$FE world_$W.json res/fedit_$NAME.json > /dev/null 2>&1; python3 rescore.py world_$W.json res/fedit_$NAME.json; HF_HUB_OFFLINE=1 GPU_UTIL=0.35 ../.venv/bin/python ../eval_math.py ../edits/$FE res/fedit_${NAME}_gsm.json --gsm8k --n 200 > /dev/null 2>&1; python3 -c \"import json;print('gsm', json.load(open('res/fedit_${NAME}_gsm.json'))['summary']['accuracy'])\"; HF_HUB_OFFLINE=1 ../.venv/bin/python facts_chain_eval.py world_$W.json res/fc_fedit_$NAME.json ../edits/$FE 2>/dev/null | grep -E ' (new|both) '" | tee "$RUN/result.txt"
