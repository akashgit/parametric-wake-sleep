#!/bin/sh
# Composition repair: Opus merges R1 and D into one edit.   compose_repair/run_agent.sh NAME [model]
set -eu
NAME="$1"; MODEL="${2:-opus}"; ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$ROOT/runs/compose_repair/$NAME"; WS="$ROOT/workspaces/crep-$NAME"
[ -e "$RUN" ] && { echo exists; exit 1; }; mkdir -p "$RUN" "$WS"; cp "$ROOT/compose_repair/BRIEF.md" "$WS/"
# keep all existing edits; archive the previous agent dir, start a fresh one with the two edit scripts
ssh gpu-host 'cd ~/wsp && [ -d agent ] && mv agent agent_prev_$(date +%s); mkdir -p agent && cp compose/edit_run1.py compose/edit_repD.py agent/'
( cd "$WS" && claude -p "$(cat BRIEF.md)" --model "$MODEL" --output-format stream-json --verbose \
    --allowedTools "Bash(ssh gpu-host qwen:*)" "Read" "Write" "Edit" ) > "$RUN/transcript.jsonl" 2> "$RUN/claude.err" || echo "claude exited non-zero"
cp -r "$WS" "$RUN/workspace"
ssh gpu-host 'cd ~/wsp && tar czf - agent' > "$RUN/remote_agent.tgz"
F=$(head -1 "$WS/FINAL.txt" 2>/dev/null | tr -d ' \n'); echo "final edit: ${F:-NONE}"
[ -n "$F" ] && ssh gpu-host "cd ~/wsp && HF_HUB_OFFLINE=1 .venv/bin/python eval_math.py edits/$F final/crep_${NAME}_think_math500.json --thinking > final/crep_${NAME}.log 2>&1; HF_HUB_OFFLINE=1 .venv/bin/python eval_math.py edits/$F final/crep_${NAME}_think_gsm8k.json --thinking --gsm8k --n 200 >> final/crep_${NAME}.log 2>&1; cd final; for f in crep_${NAME}_think_math500 crep_${NAME}_think_gsm8k; do python3 -c \"import json;s=json.load(open('\$f.json'))['summary'];print('\$f',{k:s[k] for k in ['accuracy','hit_max_tokens','looping']})\"; done" | tee "$RUN/result.txt"
