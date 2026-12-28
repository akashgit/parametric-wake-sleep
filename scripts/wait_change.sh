#!/bin/bash
# Block until the experiment status changes (a file finished, a dream round scored, an online cycle finished, a driver died)
# or MAX seconds pass; then print the status.   bash wait_change.sh [MAX=1800]
MAX=${1:-1800}; S=~/frontier-math/wake-sleep/scripts/status.sh
key() { bash $S 2>/dev/null | grep -v -E "free|wsp/pc/online" | sed -E 's/ = [0-9.]+.*\|/ |/'; }
k0=$(key); t=0
while [ $t -lt $MAX ]; do sleep 60; t=$((t + 60)); [ "$(key)" != "$k0" ] && break; done
bash $S
