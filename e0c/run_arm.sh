#!/bin/sh
# One E0c episode.   e0c/run_arm.sh <arm: static|compute|actonly> <B seed> <run-name> [model]
set -eu
ARM="$1"; SEED="$2"; NAME="$3"; MODEL="${4:-opus}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
B="$ROOT/runs/e0c/B_s$SEED"
RUN="$ROOT/runs/e0c/$NAME"; WS="$ROOT/workspaces/e0c-$NAME"
[ -e "$RUN" ] && { echo "run exists"; exit 1; }
mkdir -p "$RUN" "$WS"
MAXU="${MAX_UNITS:-64}"
cat "$ROOT/e0c/BRIEF_common.md" "$ROOT/e0c/BRIEF_$ARM.md" | sed "s/add up to 64 new hidden units/add up to $MAXU new hidden units/" > "$WS/BRIEF.md"
[ "$MAXU" = 0 ] && sed -i "" "s/add up to 0 new hidden units/add NO new hidden units (the edit must be in place: 64 units)/" "$WS/BRIEF.md"

case "$ARM" in
  static)
    cp "$B/B.json" "$WS/"
    TOOLS="Read Write" ;;
  compute)
    cp "$B/B.json" "$B/B.npz" "$WS/"
    TOOLS="Read Write Edit Bash(python3:*)" ;;
  actonly)
    PORT=$((9100 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ')))
    python3 "$ROOT/e0c/server.py" "$B/B.npz" "$RUN" "$PORT" 300 "$MAXU" > "$RUN/server.out" 2>&1 &
    SERVER=$!; trap 'kill $SERVER 2>/dev/null || true' EXIT; sleep 1
    printf '#!/bin/sh\nE0C_PORT=%s exec python3 "%s/e0c/client.py" "$@"\n' "$PORT" "$ROOT" > "$WS/e0c"; chmod +x "$WS/e0c"
    TOOLS="Read Write Edit Bash(./e0c:*) Bash(python3:*)" ;;
esac

echo "E0c $ARM seed=$SEED model=$MODEL -> $WS"
# shellcheck disable=SC2086
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools $TOOLS ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"

if [ "$ARM" != "actonly" ]; then
  if [ -f "$WS/edited.json" ]; then
    python3 -c "
import sys, json; sys.path.insert(0, '$ROOT/e0c')
from common import load, score, edit_stats
P0 = load('$B/B.npz')
try:
    P1 = load('$WS/edited.json'); out = {**score(P1), **edit_stats(P0, P1)}; out['within_unit_cap'] = out['units_added'] <= $MAXU
except Exception as e:
    out = {'error': str(e)}
open('$RUN/result.json', 'w').write(json.dumps(out, indent=2)); print(json.dumps(out))"
  else
    echo '{"error": "no edited.json"}' > "$RUN/result.json"
  fi
fi
python3 "$ROOT/e0c/audit.py" "$RUN" || true
cat "$RUN/result.json"
