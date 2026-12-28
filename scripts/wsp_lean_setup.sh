#!/bin/bash
# Set up Lean on the minicloud workspace for remote Lean checks (subtree.py / dream.py with LEAN_REMOTE set). Idempotent; rerun
# after the workspace moves node (/scratch is node-local and empty after a move).
#   bash ~/frontier-math/wake-sleep/scripts/wsp_lean_setup.sh [HOST=wsp.minic]
# Layout on HOST: ~/.elan (toolchain, in home), /scratch/lean/grh (base project, fully built), /scratch/lean/sb/<name> (sandboxes:
# own src + own copy of .lake/build, .lake/packages symlinked to the base; made on first use by subtree.py).
set -eu
H=${1:-wsp.minic}; GRH=~/frontier-math/proofcomp/rh/grh-lean/grh
TC=$(cat $GRH/lean-toolchain)
ssh $H "test -x ~/.elan/bin/lake || (curl -sSf https://elan.lean-lang.org/elan-init.sh | sh -s -- -y --default-toolchain $TC --no-modify-path)"
ssh $H "~/.elan/bin/elan toolchain install $TC >/dev/null 2>&1 || true; mkdir -p /scratch/lean/sb"
rsync -a --delete --exclude .lake --exclude .git $GRH/ $H:/scratch/lean/grh/
ssh $H "ulimit -n 65536; cd /scratch/lean/grh && export PATH=\$HOME/.elan/bin:\$PATH && lake exe cache get && lake build Lib New Main 2>&1 | tail -5 && touch .built"
echo "[wsp_lean_setup] done: $(ssh $H 'du -sh /scratch/lean/grh; df -h /scratch | tail -1')"
