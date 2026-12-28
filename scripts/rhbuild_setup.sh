#!/bin/bash
# Build Alpöge's original RH proof on the rhbuild CPU workspace (resume-safe).   nohup bash rhbuild_setup.sh > ~/rhbuild.log 2>&1 &
set -x
ulimit -n 65536
[ -x ~/.elan/bin/elan ] || (curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain none)
export PATH=$HOME/.elan/bin:$PATH
[ -d ~/rh_orig ] || git clone --depth 1 https://github.com/tamnd/riemann-lean ~/rh_orig
cd ~/rh_orig/lean
lake --version
[ -f .cache_ok ] || (lake exe cache get && touch .cache_ok)
date; LEAN_NUM_THREADS=${JOBS:-96} lake build 2>&1 | tail -n 400 > ~/rhbuild_lake_tail.log; rc=${PIPESTATUS[0]}; echo "lake rc=$rc"; date
[ "$rc" = 0 ] && touch ~/rh_orig/lean/.build_done
