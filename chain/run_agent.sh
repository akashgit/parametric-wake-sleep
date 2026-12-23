#!/bin/sh
# Chain level 2: Opus sleeps ◇ (defined via the slept ⊛) into the cons_v6 model.   chain/run_agent.sh NAME [model]
set -eu
NAME="$1"; MODEL="${2:-opus}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/runs/chain/$NAME"; WS="$ROOT/workspaces/chain-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$ROOT/chain/BRIEF.md" "$WS/"
ssh gpu2 'rm -rf ~/wsp/opagent2 && mkdir -p ~/wsp/opagent2/prev_cons_scripts'
tar czf - -C "$ROOT/runs/consol/opus-2/workspace/s" $(cd "$ROOT/runs/consol/opus-2/workspace/s" && ls *.py) | ssh gpu2 'tar xzf - -C ~/wsp/opagent2/prev_cons_scripts'
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu2 opq2:*)" "Read" "Write" "Edit" "Bash(cd:*)" "Bash(ls:*)" "Bash(cat:*)" "Bash(python3:*)" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu2 "cd ~/wsp && tar czf - opagent2" > "$RUN/remote_opagent2.tgz"
F=$(head -1 "$WS/FINAL.txt" 2>/dev/null | tr -d ' \n'); echo "final edit: ${F:-NONE}"
[ -n "$F" ] && ssh gpu2 "cd ~/wsp/facts && CUDA_VISIBLE_DEVICES=1 HF_HUB_OFFLINE=1 ../.venv/bin/python chain2_eval.py ../edits/$F res/chain2_$NAME.json 2>/dev/null | tail -2; CUDA_VISIBLE_DEVICES=1 HF_HUB_OFFLINE=1 GPU_UTIL=0.35 ../.venv/bin/python ../eval_math.py ../edits/$F res/chain2_${NAME}_gsm.json --gsm8k --n 200 2>/dev/null | tail -1" | tee "$RUN/result.txt"
