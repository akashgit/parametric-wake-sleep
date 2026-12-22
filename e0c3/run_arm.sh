#!/bin/sh
# E0c v3: Opus edits a tiny transformer to add subtraction.   e0c3/run_arm.sh <inplace|widen> SEED NAME [model]
set -eu
VAR="$1"; SEED="$2"; NAME="$3"; MODEL="${4:-opus}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/runs/e0c3/$NAME"; WS="$ROOT/workspaces/e0c3-$NAME"; [ -e "$RUN" ] && { echo exists; exit 1; }
mkdir -p "$RUN" "$WS"; cp "$ROOT/runs/e0c3/B_s$SEED/B.pt" "$WS/"; [ "${WEIGHTS_ONLY:-0}" = 1 ] || cp "$ROOT/e0c3/model.py" "$WS/"
if [ "$VAR" = inplace ]; then AL="the architecture is FIXED (d=128, 4 heads, 512 MLP units per block): edit in place, though you may repurpose existing units, heads or directions."
else AL="you may WIDEN each block's MLP by up to 256 extra hidden units (append rows to fc.weight/fc.bias and columns to out.weight). Everything else stays the same shape."; fi
BR="$ROOT/e0c3/BRIEF.md"; [ "${WEIGHTS_ONLY:-0}" = 1 ] && BR="$ROOT/e0c3/BRIEF_weightsonly.md"
sed "s|{ALLOWANCE}|$AL|" "$BR" > "$WS/BRIEF.md"
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Read" "Write" "Edit" "Bash(python3:*)" "Bash(python:*)" "Bash(cd:*)" "Bash(ls:*)" "Bash(cat:*)" "Bash(mkdir:*)" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
python3 - "$ROOT" "$WS" "$RUN" "$SEED" <<'PY'
import sys, json, torch; root, ws, run, seed = sys.argv[1:]
sys.path.insert(0, root + "/e0c3"); from model import load, accuracy, PLUS, MINUS
B0 = torch.load(f"{root}/runs/e0c3/B_s{seed}/B.pt")
try:
    m = load(ws + "/edited.pt"); E = torch.load(ws + "/edited.pt")
    changed = sum(int((E[k][tuple(slice(0, s) for s in B0[k].shape)] != B0[k]).sum()) for k in B0)
    added = sum(E[k].numel() - B0[k].numel() for k in B0)
    out = {"add": accuracy(m, PLUS, n=5000, seed=999), "sub": accuracy(m, MINUS, n=5000, seed=999),
           "existing_params_changed": changed, "params_added": added, "mlp_widths": [m.blocks[i].fc.out_features for i in range(2)]}
except Exception as e:
    out = {"error": str(e)}
open(run + "/result.json", "w").write(json.dumps(out, indent=2)); print(json.dumps(out))
PY
[ "${WEIGHTS_ONLY:-0}" = 1 ] && grep -nE "accuracy\(|answer\(|cache|\.forward|model\(|make\(|softmax|layer_norm|LayerNorm\(|F\.relu\(|torch\.relu\(" "$WS"/*.py 2>/dev/null | sed 's/^/WO-AUDIT: /' | head -40
grep -lE "backward\(|optim\.|lstsq|pinv|requires_grad_\(True\)|linalg\.solve" "$WS"/*.py 2>/dev/null | sed 's/^/AUDIT FLAG: /' || true
