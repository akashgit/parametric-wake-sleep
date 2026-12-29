#!/bin/bash
# Practise the new teach2 sub-steps of round R early (sharded over every server of each arm), for runs whose teach2 is done,
# while the round script still waits for stragglers. The round script's later passes skip steps already tried.
#     bash early_sub.sh R RUN ...
R=$1; shift; W=~/frontier-math/wake-sleep; BP=$W/runs/bp; D=$BP/clean/data_$R.jsonl; cd $W/proofcomp/rh
export LEAN_THREADS=2 LEAN_MEM=16000
APP="bpc$R@8308:wsp3 bpc$R@8301:wsp2 bpc$R@8325:wsp5"
FROZEN="bpbase3@8307:wsp3 bpbase1@8306:wsp bpbase5g0@8320:wsp5 bpbase5g1@8321:wsp5"
RETR="bpfrozenw@8305:wsp bpbase5g2@8322:wsp5 bpbase5g3@8323:wsp5 bpbase5g4@8324:wsp5"
slots() { [ $1 = wsp5 ] && echo 56 || echo 24; }
csv() { seq -s, $1 $2 | sed 's/,$//'; }
arm() { local run=$1 c=$2 sc=$3 servers=($4); shift 4; local k=${#servers[@]}
  for i in $(seq 0 $((k-1))); do local s=${servers[$i]} h=${servers[$i]##*:}
    env LEAN_REMOTE=$h.minic BP_SLOTS=$(slots $h) python3 bpteach.py $run practice $c --arm ${s%:*} --n 16 --par 12 --solved-cycles $sc --shard $i/$k "$@" >> $BP/$run/practice_$c.log 2>&1 &
  done; }
for run in "$@"; do a=$(cat $BP/clean/round${R}_$run.cyc)
  arm $run $a $(csv 0 $a) "$APP"
  arm $run $((100+a)) 0,$(csv 101 $((100+a))) "$FROZEN"
  arm $run $((200+a)) 0,$(csv 201 $((200+a))) "$RETR" --retrieve 4 --retrieve-data $D
done; wait; echo "early sub-step practice done: $*"
