#!/bin/bash
# Kills any single Lean check whose anonymous memory passes LIMIT_KB (default 20 GB) and leaves "$file.memkill" next to its
# input file, so the checker records "memory limit exceeded" for that candidate. Normal checks use ~1-3 GB.
LIMIT_KB=${1:-20000000}
while true; do
  for p in $(pgrep -x lean); do
    a=$(awk '/^RssAnon/{print $2}' /proc/$p/status 2>/dev/null)
    if [ -n "$a" ] && [ "$a" -gt "$LIMIT_KB" ]; then
      f=$(tr '\0' '\n' < /proc/$p/cmdline | grep '\.lean$' | tail -1)
      [ -n "$f" ] && touch "$f.memkill"; kill -9 $p
      echo "$(date '+%m-%d %H:%M:%S') killed $p $((a/1000000)) GB $f" >> ~/lean_watchdog.log
    fi
  done
  sleep 3
done
