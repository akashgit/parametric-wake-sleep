#!/bin/bash
# usage: e0_queue.sh GPU QUEUE   worker for one GPU: repeatedly pop the first line of QUEUE (flock) and run it as
#   e0_run.sh-style job (own process group, leftovers killed); a line is "LOGFILE<TAB>COMMAND...". Exits when QUEUE is empty.
G=$1; Q=$2; cd /scratch/bp
while true; do
  line=$(flock $Q.lock bash -c "head -n 1 $Q; sed -i 1d $Q")
  [ -z "$line" ] && break
  log=$(echo "$line" | cut -f1); cmd=$(echo "$line" | cut -f2-)
  echo "$(date +%H:%M:%S) GPU $G start $log" >> $Q.done
  setsid bash -c "trap 'kill -- -\$\$ 2>/dev/null' EXIT; CUDA_VISIBLE_DEVICES=$G $cmd > $log 2>&1" < /dev/null
  echo "$(date +%H:%M:%S) GPU $G end $log rc=$?" >> $Q.done
done
