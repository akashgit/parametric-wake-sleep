#!/bin/zsh
# usage: ask.sh "<message>"  -- queries memory model, logs Q/A
LOG=/Users/USER/agent-ws/rb-opus-mem2-clean/logs/queries.log
out=$(ssh gpu3 mem ask "$1" 2>&1)
printf 'Q: %s\nA: %s\n---\n' "$1" "$out" >> $LOG
printf 'Q: %s\nA: %s\n\n' "$1" "$(print -r -- "$out" | cut -c1-700)"
