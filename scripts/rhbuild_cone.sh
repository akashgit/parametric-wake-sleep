#!/bin/bash
# Wait for the original-proof build, then compute the dependency cone of the main theorems.
export PATH=$HOME/.elan/bin:$PATH; ulimit -n 65536
while [ ! -f ~/rh_orig/lean/.build_done ]; do grep -q "lake rc=[1-9]" ~/rhbuild.log && { echo "build failed"; exit 1; }; sleep 120; done
cd ~/rh_orig/lean && date && lake env lean ~/DepCone.lean > ~/depcone.log 2>&1; echo "cone rc=$?"; date; tail -3 ~/depcone.log
