#!/bin/bash
for p in $(pgrep -f "bash .*/lean_watchdog[.]sh"); do kill $p; done
nohup setsid bash ~/lean_watchdog.sh 12000000 > /dev/null 2>&1 < /dev/null &
sleep 1; echo "$(hostname): $(pgrep -fc 'bash .*/lean_watchdog[.]sh') watchdog(s): $(ps -o args= -p $(pgrep -f 'bash .*/lean_watchdog[.]sh') | head -2 | tr '\n' ';')"
