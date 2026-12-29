#!/bin/bash
# Resource watcher for the running minicloud workspaces. Every INTERVAL s: disk use of / and /scratch, cgroup memory vs its cap,
# new OOM kills, and NODE-level available memory and load (wsp/wsp2/wsp3 share one node: 160 CPUs, 396 GB, while each container's
# memory cap is 425 GB, so the per-container % alone cannot see the node filling up). Logs to /tmp/pc/logs/minic_watch.log; exits
# with an ALERT line when disk > DISK%, memory > MEM% of the cap, node MemAvailable < AVAIL%, load > LOAD, or the OOM-kill count rises.
#     bash watch_minic.sh [INTERVAL=300] [DISK=85] [MEM=85] [AVAIL=12] [LOAD=320]
INT=${1:-300}; DISK=${2:-85}; MEM=${3:-85}; AVAIL=${4:-12}; LOAD=${5:-320}; LOG=/tmp/pc/logs/minic_watch.log; B=/tmp/pc/logs/oom0; mkdir -p $B; rm -f $B/*
HOSTS_FALLBACK="wsp wsp2 wsp3 wsp5 wsp6 rhbuild"
while true; do
  hs=$(minic workspaces 2>/dev/null | awk '$2=="running"{print $1}'); [ -z "$hs" ] && hs=$HOSTS_FALLBACK     # minic can be rate-limited
  for h in $hs; do
    l=$(ssh -o ConnectTimeout=20 -o BatchMode=yes $h.minic 'd=$(df --output=pcent / /scratch 2>/dev/null | tr -dc "0-9\n" | sort -n | tail -1); c=$(awk "/^anon /{print \$2}" /sys/fs/cgroup/memory.stat); m=$(cat /sys/fs/cgroup/memory.max); [ "$m" = max ] && m=$(free -b | awk "/Mem/{print \$2}"); o=$(awk "/^oom_kill /{print \$2}" /sys/fs/cgroup/memory.events); av=$(awk "/MemTotal/{t=\$2} /MemAvailable/{a=\$2} END{print int(100*a/t)}" /proc/meminfo); ld=$(cut -d" " -f1 /proc/loadavg | cut -d. -f1); echo "$d $((100*c/m)) $o $av $ld"' 2>/dev/null)
    [ -z "$l" ] && { echo "$(date +%H:%M) $h unreachable" >> $LOG; continue; }
    read d mem o av ld <<< "$l"; echo "$(date +%H:%M) $h disk ${d}% mem ${mem}% oom_kill $o node_avail ${av}% load $ld" >> $LOG
    [ -f $B/$h ] || echo $o > $B/$h; o0=$(cat $B/$h)
    if [ "$d" -gt "$DISK" ] || [ "$mem" -gt "$MEM" ] || [ "$o" -gt "$o0" ] || [ "$av" -lt "$AVAIL" ] || [ "$ld" -gt "$LOAD" ]; then
      echo "ALERT $(date +%H:%M) $h disk ${d}% mem ${mem}% oom_kill $o0->$o node_avail ${av}% load $ld"; exit 0; fi
  done
  sleep $INT
done
