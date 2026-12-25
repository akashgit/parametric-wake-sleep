#!/bin/bash
# usage: run_agent.sh RUN   (workspace ~/agent-ws/eagent-RUN, transcript -> runs/parametric_memory/RUN/)
set -u; RUN_NAME=${1:-opus-1}; HERE=$(cd "$(dirname "$0")" && pwd); RUN=$HERE/../../runs/parametric_memory/$RUN_NAME; WS=~/agent-ws/eagent-$RUN_NAME
mkdir -p "$RUN" "$WS"; cp "$HERE/BRIEF.md" "$WS/"
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model opus --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host eq:*)" "Read(./**)" "Write(./**)" "Edit(./**)" "Bash(ls:*)" \
    --disallowedTools "Read(//Users/**/frontier-math/**)" "Read(/tmp/**)" "Bash(cat:*)" "Bash(find:*)" "Bash(grep:*)" "WebSearch" "WebFetch" < /dev/null ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace" 2>/dev/null; echo done
