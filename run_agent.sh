#!/bin/sh
# Run one E0a episode: start B, let Opus (A) talk to it, save everything.
#
#   ./run_agent.sh <config> <seed> <run-name> [model]
#   ./run_agent.sh configs/e0a1_free.json 1001 e0a1-opus-s1001
#   BUDGET=3000 ./run_agent.sh ...        # override the config query budget
#
# Use a FRESH seed per run (never one whose weights were dumped before).
# Outputs land in runs/<run-name>/: log.jsonl (every query), transcript.jsonl (A's full session),
# result.json (score), B_weights.npz (dumped after submit), workspace/ (A's notes.md and report.md).
set -eu
CONFIG="$1"; SEED="$2"; NAME="$3"; MODEL="${4:-opus}"
ROOT="$(cd "$(dirname "$0")" && pwd)"
RUN="$ROOT/runs/$NAME"
WS_DIR="$ROOT/workspaces/$NAME"   # A's sandbox, kept outside runs/ so A never sees run artifacts
PORT="${WS_PORT:-$((8800 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ')))}"

[ -e "$RUN" ] && { echo "run $NAME already exists"; exit 1; }
mkdir -p "$RUN" "$WS_DIR"
cp "$ROOT/agent/BRIEF.md" "$WS_DIR/BRIEF.md"
# A's restricted tool: only info / probe / submit.
cat > "$WS_DIR/ws" <<EOF
#!/bin/sh
case "\$1" in info|probe|submit) ;; *) echo '{"error": "allowed commands: info, probe, submit"}'; exit 1;; esac
WS_PORT=$PORT PYTHONPATH="$ROOT" exec python3 -m ws "\$@"
EOF
chmod +x "$WS_DIR/ws"

PYTHONPATH="$ROOT" python3 -m ws --port "$PORT" serve --config "$CONFIG" --seed "$SEED" --run "$RUN" ${BUDGET:+--budget "$BUDGET"} > "$RUN/server.out" 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
sleep 1

echo "B server pid=$SERVER port=$PORT. Running A ($MODEL) in $WS_DIR ..."
( cd "$WS_DIR" && claude -p "$(cat BRIEF.md)" --model "$MODEL" \
    --output-format stream-json --verbose \
    --allowedTools "Bash(./ws:*)" "Bash(python3:*)" "Read" "Write" "Edit" \
  ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero (see $RUN/claude.err)"

cp -r "$WS_DIR" "$RUN/workspace"
WS_PORT=$PORT PYTHONPATH="$ROOT" python3 -m ws --port "$PORT" shutdown || echo "(no submission, so B's weights were not dumped)"
python3 "$ROOT/tools/audit.py" "$RUN" || true
[ -f "$RUN/result.json" ] && cat "$RUN/result.json"
