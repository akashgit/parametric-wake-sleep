#!/bin/bash
# P1 relaunch (29 Dec 15:50) after the ssh rate-limit stall: every unfinished protocol at once, all servers up
cd ~/frontier-math/wake-sleep; L=scripts/p1_launch.sh
bash $L retry128 128 "base=bpbase5g0@8320,base=bpbase5g1@8321,base=bpbase5g2@8322,base=bpbase6g3@8333" &
bash $L bpc3_128 128 "bpc3@8325,bpc3@8308,bpc3@8301" &
bash $L ttt_v0 128 "bpc3@8332,bpc3@8336" --adapter-by-file &
bash $L icl_v0 128 "bpc3@8325,bpc3@8308,bpc3@8301" --icl runs/bp/ttt/v0/icl.jsonl &
bash $L spdet128 128 "spdet@8305" --runs det1,det2 &
bash $L spcon128 128 "spcon@8307" --runs con1 &
bash $L bpc3s1_128 128 "bpc3s1@8324" &
bash $L bpc3s2_128 128 "bpc3s2@8327" &
bash $L goedel128 128 "goedel=goedel@8330#16000,goedel=goedel@8331#16000,goedel=goedel@8334#16000,goedel=goedel@8335#16000" &
wait; echo "p1 queue2 done $(date +%H:%M)"
