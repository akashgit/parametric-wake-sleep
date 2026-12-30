#!/bin/bash
# Exit (= notify) when the adaptive3 driver ends a round, aborts, finishes, dies, or stalls for 45 min.  bash scripts/watch_adapt2.sh NAME PID
cd ~/frontier-math/wake-sleep; L=runs/bp/adapt3/$1/logs; P=$2
n0=$(grep -c "solved so far" $L/driver.log 2>/dev/null); n0=${n0:-0}
while true; do
  sleep 60
  grep -q "ABORT\|=== DONE" $L/driver.log 2>/dev/null && { echo "DRIVER ENDED:"; tail -n 8 $L/driver.log; exit 0; }
  kill -0 $P 2>/dev/null || { echo "DRIVER PROCESS GONE"; tail -n 8 $L/driver.log; exit 0; }
  n=$(grep -c "solved so far" $L/driver.log); [ $n -ge $((n0 + 3)) ] && { echo "ROUND ENDED"; tail -n 6 $L/driver.log; exit 0; }
  [ -z "$(find $L -newermt '-45 minutes' -type f | head -1)" ] && { echo "STALL: no log written for 45 min"; tail -n 5 $L/driver.log; exit 0; }
done
