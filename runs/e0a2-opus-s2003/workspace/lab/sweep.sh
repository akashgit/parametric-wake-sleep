#!/bin/sh
cd /Users/USER/frontier-math/wake-sleep/workspaces/e0a2-opus-s2003/lab
for a in tanh relu; do for h in 16 32 64 128; do python3 fit.py $a $h; done; done
python3 fit.py relu 64 2
python3 fit.py tanh 64 2
