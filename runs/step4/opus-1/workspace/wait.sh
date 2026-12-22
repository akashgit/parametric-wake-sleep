#!/bin/bash
# usage: wait.sh FILE  -- polls the box until FILE exists in the working dir
for i in $(seq 1 120); do
  sleep 60
  n=$(ssh gpu-host qwen get "$1" 2>/dev/null | head -c 10 | wc -c)
  if [ "$n" -gt 0 ]; then echo "done $1"; exit 0; fi
done
echo timeout
