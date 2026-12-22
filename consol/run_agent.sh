#!/bin/sh
# Consolidation task: Opus moves "a ⊛ b = 2a + b" from context into Qwen's weights.   consol/run_agent.sh NAME [model]
set -eu
NAME="$1"; MODEL="${2:-opus}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/runs/consol/$NAME"; WS="$ROOT/workspaces/consol-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$ROOT/consol/${BRIEF:-BRIEF.md}" "$WS/BRIEF.md"
ssh gpu-host "rm -rf ~/wsp/opagent && mkdir -p ~/wsp/opagent"
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host opq:*)" "Read" "Write" "Edit" "Bash(cd:*)" "Bash(ls:*)" "Bash(cat:*)" "Bash(python3:*)" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host "cd ~/wsp && tar czf - opagent" > "$RUN/remote_opagent.tgz"
F=$(cat "$WS/FINAL.txt" 2>/dev/null | head -1 | tr -d ' \n'); echo "final edit: ${F:-NONE}"
[ -n "$F" ] && ssh gpu-host "cd ~/wsp/op && for fl in '' '--plus'; do HF_HUB_OFFLINE=1 ../.venv/bin/python op_eval.py ../edits/$F res_${NAME}\$fl.json \$fl 2>/dev/null | grep acc; done; HF_HUB_OFFLINE=1 ../.venv/bin/python ../eval_math.py ../edits/$F res_${NAME}_gsm.json --gsm8k --n 200 2>/dev/null | tail -1" | tee "$RUN/result.txt"
