#!/bin/bash
# P1 queue (29 Dec): launch each protocol once its server answers. Every protocol: 128 fresh samples per Opus-stuck step.
cd ~/frontier-math/wake-sleep
up() { until curl -s -m 5 localhost:$1/v1/models | grep -q "\"$2\""; do sleep 60; done; }
L=scripts/p1_launch.sh
bash $L spder128 128 "spder@8306" --runs der1 &
bash $L spcon128 128 "spcon@8307" --runs con1 &
( up 8305 spdet; bash $L spdet128 128 "spdet@8305" --runs det1,det2 ) &
( up 8332 bpc3; bash $L ttt_v0 128 "bpc3@8332" --adapter-by-file &
  bash $L icl_v0 128 "bpc3@8325,bpc3@8308,bpc3@8301" --icl runs/bp/ttt/v0/icl.jsonl & wait ) &
( up 8324 bpc3s1; bash $L bpc3s1_128 128 "bpc3s1@8324" ) &
( up 8327 bpc3s2; bash $L bpc3s2_128 128 "bpc3s2@8327" ) &
wait; echo "p1 queue done $(date +%H:%M)"
