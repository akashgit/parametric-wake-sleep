#!/bin/bash
# Resource watcher for the running minicloud workspaces. Every INTERVAL s: disk use of / and /scratch, cgroup memory vs its cap,
# new OOM kills. Logs one line per host to /tmp/pc/logs/minic_watch.log; exits with an ALERT line (so the caller is notified) when
#   disk > DISK% , memory > MEM% of the cap, or the OOM-kill count rises.      bash watch_minic.sh [INTERVAL=300] [DISK=85] [MEM=85]
INT=${1:-300}; DISK=${2:-85}; MEM=${3:-85}; LOG=/tmp/pc/logs/minic_watch.log; B=/tmp/pc/logs/oom0; mkdir -p $B; rm -f $B/*   # OOM-kill baselines per host (bash 3: no assoc arrays)
while true; do
  for h in $(minic workspaces 2>/dev/null | awk '$2=="running"{print $1}'); do
    l=$(ssh -o ConnectTimeout=20 -o BatchMode=yes $h.minic 'd=$(df --output=pcent / /scratch 2>/dev/null | tr -dc "0-9\n" | sort -n | tail -1); c=$(awk "/^anon /{print \$2}" /sys/fs/cgroup/memory.stat); m=$(cat /sys/fs/cgroup/memory.max); [ "$m" = max ] && m=$(free -b | awk "/Mem/{print \$2}"); o=$(awk "/^oom_kill /{print \$2}" /sys/fs/cgroup/memory.events); echo "$d $((100*c/m)) $o"' 2>/dev/null)
    [ -z "$l" ] && { echo "$(date +%H:%M) $h unreachable" >> $LOG; continue; }
    read d mem o <<< "$l"; echo "$(date +%H:%M) $h disk ${d}% mem ${mem}% oom_kill $o" >> $LOG
    [ -f $B/$h ] || echo $o > $B/$h; o0=$(cat $B/$h)
    if [ "$d" -gt "$DISK" ] || [ "$mem" -gt "$MEM" ] || [ "$o" -gt "$o0" ]; then
      echo "ALERT $(date +%H:%M) $h disk ${d}% mem ${mem}% oom_kill $o0->$o"; exit 0; fi
  done
  sleep $INT
done
