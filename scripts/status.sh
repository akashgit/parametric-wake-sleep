#!/bin/bash
# Compact status of the in-flight wake-sleep experiments (runs, quick test, online sleep, minicloud storage).
RUNS=~/frontier-math/wake-sleep/runs/proofcomp_rh; FQ=~/frontier-math/wake-sleep-state/fq
for r in frames3cap frames3capskill frames3rag frames3ragskill frames2c0 frames2text; do
  python3 - "$RUNS/$r/frames/chunks.json" "$r" <<'EOF'
import json, sys, os
p, r = sys.argv[1:]
L = json.load(open(p)) if os.path.exists(p) else []
d = {x["file"]: x for x in L}; s0 = sum(x["size0"] for x in d.values()); s1 = sum(x["size1"] for x in d.values())
sk = sum(x.get("size_opus", x["size1"]) - x["size1"] for x in d.values())
print(f"{r:16s} {len(d):2d}/22 files  {s1}/{s0} = {s1 / s0 if s0 else 0:.3f}" + (f"  (prover saved {sk})" if "skill" in r else "")
      + (f"  lib {L[-1].get('lib_chars')}" if L and "lib_chars" in L[-1] else ""), "| running" if os.popen(f"pgrep -f 'rhrun.py .* {r} '").read() else "| NOT RUNNING")
EOF
done
for f in $FQ/*_r*/score.json; do [ -f $f ] && echo "fq $(basename $(dirname $f)): $(python3 -c "import json;d=json.load(open('$f'));print(d['files_size0'],'->',d['files_size1'],d['ok'])")"; done
for o in frames3capskill frames3ragskill; do echo "$o cycles: $(ls /tmp/pc/online/$o/ 2>/dev/null | tr "\n" " ")"; done
ssh wsp.minic 'df -h ~ /scratch | tail -2 | awk "{print \$6, \$5, \$4\" free\"}"; ls -d ~/wsp/pc/online/*/c*/comb 2>/dev/null | tr "\n" " "' 2>/dev/null
