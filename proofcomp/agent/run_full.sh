#!/bin/sh
# Whole-file compression baseline: Opus sees the entire flattened file.   agent/run_full.sh TASK RUNNAME
set -eu
TASK="$1"; NAME="$2"; PC="$(cd "$(dirname "$0")/.." && pwd)"; RUN="$PC/../runs/proofcomp/$NAME/$TASK"; WS="$HOME/agent-ws/pc-$NAME-$TASK"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"
cp "$PC/agent/BRIEF_full.md" "$WS/BRIEF.md"; cp "$PC/bench/$TASK/${SRC:-flat}.lean" "$WS/task.lean"
printf 'TASK=%s\nPC=%s\nBUDGET=40\n' "$PC/bench/$TASK" "$PC" > "$WS/.pcx"; cp "$PC/agent/pcx" "$WS/pcx"
( cd "$WS" && PATH="$WS:$PATH" claude -p "$(cat BRIEF.md)" --model opus --output-format stream-json --verbose \
    --allowedTools "Bash(pcx:*)" "Bash(./pcx:*)" "Read(./**)" "Write(./**)" "Edit(./**)" "Bash(ls:*)" \
    --disallowedTools "Read(//Users/**/frontier-math/**)" "Bash(cat:*)" "Bash(find:*)" "Bash(grep:*)" < /dev/null ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
[ -f "$WS/final.lean" ] && python3 "$PC/check.py" "$PC/bench/$TASK" "$WS/final.lean" --json > "$RUN/score.json"; cat "$RUN/score.json" 2>/dev/null | python3 -c "import json,sys; r=json.load(sys.stdin); print('$TASK', {k:v for k,v in r.items() if k!='errors'})" | tee "$RUN/result.txt"
