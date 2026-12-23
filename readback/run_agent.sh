#!/bin/sh
# Read-back: Opus answers questions using a Qwen memory model.   readback/run_agent.sh NAME PORT(8011 memory | 8012 plain)
set -eu
NAME="$1"; PORT="$2"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; RUN="$ROOT/runs/readback/$NAME"; WS="$ROOT/workspaces/rb-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$ROOT/readback/BRIEF.md" "$ROOT/readback/questions.json" "$WS/"
ssh gpu3 "rm -rf ~/wsp/readback && mkdir -p ~/wsp/readback && echo $PORT > ~/wsp/readback/port"
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model opus --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu3 mem:*)" "Read" "Write" "Edit" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"; ssh gpu3 'cat ~/wsp/readback/log.jsonl' > "$RUN/mem_log.jsonl"
cd "$ROOT/readback" && python3 score.py "$WS/answers.json" | tee "$RUN/result.txt"
