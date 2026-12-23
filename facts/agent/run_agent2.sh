#!/bin/sh
# Hybrid consolidation agent on the synthetic-facts document.   facts/agent/run_agent.sh NAME [model]
set -eu
NAME="$1"; MODEL="${2:-opus}"; ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; F="$ROOT/facts"
RUN="$ROOT/runs/facts_agent/$NAME"; WS="$ROOT/workspaces/facts-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$F/agent/BRIEF.md" "$WS/"
ssh gpu-host 'cd ~/wsp && [ -d fagent ] && mv fagent fagent_prev_$(date +%s); mkdir -p fagent ~/bin'
scp -q "$F/agent/fq" gpu-host:bin/fq
scp -q "$F/agent/${WAGENT:-world_agent.json}" gpu-host:wsp/fagent/world.json
scp -q "$F/eval_facts.py" "$F/train_facts.py" gpu-host:wsp/fagent/; scp -q "$F/agent/world_stripped.py" gpu-host:wsp/fagent/world.py
ssh gpu-host "cp ~/wsp/facts/${TEACH:-teacher_s1.json} ~/wsp/fagent/teacher_s1.json && sed -i 's/world_s1.json/world.json/' ~/wsp/fagent/train_facts.py"
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host fq:*)" "Read" "Write" "Edit" "Bash(cat:*)" "Bash(ls:*)" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host 'cd ~/wsp/fagent && tar czf - --exclude=final_model --exclude="*.safetensors" .' > "$RUN/remote_fagent.tgz"
ssh gpu-host "cd ~/wsp/facts && [ -d ../fagent/final_model ] && HF_HUB_OFFLINE=1 ../.venv/bin/python eval_facts.py ../fagent/final_model ${WFULL:-world_s1.json} res/agent_$NAME.json 2>/dev/null | grep -E '/(train|heldout)' ; HF_HUB_OFFLINE=1 GPU_UTIL=0.35 ../.venv/bin/python ../eval_math.py ../fagent/final_model res/agent_${NAME}_gsm.json --gsm8k --n 200 2>/dev/null | tail -1" | tee "$RUN/result.txt"
