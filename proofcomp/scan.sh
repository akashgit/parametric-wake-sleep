#!/bin/sh
# Flatten every post-cutoff Mathlib file whose theorems are mostly new; log one JSON line per file.
M=~/frontier-math/proofcomp/mathlib4
cd "$(dirname "$0")"
python3 - <<'PY' > /tmp/pc/scan_list.txt
import re,os
M=os.path.expanduser('~/frontier-math/proofcomp/mathlib4'); os.chdir(M)
old=set(open('/tmp/oldnames.txt').read().split()); rows=[]
for f in open('/tmp/newfiles.txt').read().split():
    if not os.path.exists(f): continue
    t=open(f).read(); n=t.count('\n')
    names=re.findall(r'^(?:@\[[^\]]*\]\s*)?(?:protected |private |nonrec )*(?:theorem|lemma) ([^\s(:{\[]+)',t,re.M)
    if not (80<n<900) or len(names)<8: continue
    if sum(x not in old for x in names)/len(names)<0.7: continue
    rows.append(f)
print("\n".join(rows))
PY
wc -l < /tmp/pc/scan_list.txt
while read f; do n=$(echo ${f#Mathlib/} | sed 's/\.lean$//' | tr / _); [ -f bench/$n/meta.json ] && continue
  timeout 900 python3 flatten.py $M/$f bench/$n > bench_logs_$n.txt 2>&1; tail -1 bench_logs_$n.txt; rm -f bench_logs_$n.txt
done < /tmp/pc/scan_list.txt
