#!/bin/sh
# Step 4: Opus edits Qwen3.5-0.8B weights (WSP-style).   step4/run_agent.sh NAME [model]
set -eu
NAME="$1"; MODEL="${2:-opus}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/runs/step4/$NAME"; WS="$ROOT/workspaces/step4-$NAME"
[ -e "$RUN" ] && { echo "exists"; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$ROOT/step4/BRIEF.md" "$WS/"
ssh gpu-host 'rm -rf ~/wsp/agent && mkdir -p ~/wsp/agent && find ~/wsp/edits -mindepth 1 -maxdepth 1 ! -name noop -exec rm -rf {} +'
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host qwen:*)" "Read" "Write" "Edit" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host 'cd ~/wsp && tar czf - agent' > "$RUN/remote_agent.tgz"
echo "final edit: $(cat "$WS/FINAL.txt" 2>/dev/null || echo NONE)"
