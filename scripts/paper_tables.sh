#!/bin/bash
# Every table for the draft in one file: docs/self_extension/RESULTS.md (regenerate any time; read-only on the data).
#     bash scripts/paper_tables.sh [LAST_ROUND]
W=~/frontier-math/wake-sleep; AN=$W/scripts/analysis; BP=$W/runs/bp; O=$W/docs/self_extension/RESULTS.md; R=${1:-2}
{
echo "# Results tables (generated $(date '+%d %b %H:%M') by scripts/paper_tables.sh; do not edit by hand)"
echo; echo "## 1. Whole theorems per arm per round, strict audit (headline.py --strict)"; echo '```'; python3 $AN/headline.py --strict; echo '```'
echo; echo "## 2. Whole theorems, pipeline check only (headline.py)"; echo '```'; python3 $AN/headline.py | tail -8; echo '```'
for r in $(seq 1 $R); do echo; echo "## 3.$r Paired steps after round $r (round_cmp.py $r)"; echo '```'; python3 $AN/round_cmp.py $r; echo '```'; done
echo; echo "## 4. E2: Opus alone, 2 more rounds (opus_more.jsonl, strict = audit_system opus2)"; echo '```'
python3 - <<'P'
import json, os
BP = os.path.expanduser("~/frontier-math/wake-sleep/runs/bp"); T = [0] * 6
for r in ["det1", "det2", "der1", "con1"]:
    L = [json.loads(l) for l in open(f"{BP}/{r}/opus_more.jsonl")]
    A = {a["key"]: a["ok"] for a in map(json.loads, open(f"{BP}/{r}/audit_system.jsonl")) if a["arm"] == "opus2" and not a.get("infra")}
    ok = lambda x: str(x.get("ok")) == "True"
    s = [x for x in L if str(x.get("in_sample")) == "True"]; so = [x for x in s if ok(x)]; ss = [x for x in so if A.get(x["key"])]
    sy = [x for x in L if str(x.get("system_solved")) == "True"]; syo = [x for x in sy if ok(x) and A.get(x["key"])]
    print(f"{r}: random sample {len(s)}: Opus alone {len(so)} (strict {len(ss)}, in the first extra round {sum(str(x.get('rounds')) == '1' for x in ss)}); system-solved targets {len(sy)}, also by Opus alone {len(syo)}")
    for i, v in enumerate([len(s), len(so), len(ss), len(sy), len(syo)]): T[i] += v
print(f"total: sample {T[0]}, Opus alone {T[1]} (strict {T[2]}); system-solved {T[3]}, also by Opus alone {T[4]}")
P
echo '```'
echo; echo "## 5. E6: Opus on hard steps (opus_steps.py --compare)"; echo '```'; for r in det1 det2 der1 con1; do python3 $AN/opus_steps.py $r --compare; done; echo '```'
for r in $(seq 1 $R); do [ -f $BP/det1/finish_app_r$r.jsonl ] || continue; echo; echo "## 6.$r E7: Opus finishes nearly-done ladders after round $r (finish.py --report --upto $r)"; for s in det1 det2 der1 con1; do python3 $AN/finish.py $s --report --upto $r; echo; done; done
echo; echo "## 7. E4: transfer to held-out theorems (transfer2.py --compare)"; echo '```'
cd $BP/transfer2; for f in *.jsonl; do echo "${f%.jsonl}: $(wc -l < $f) theorems"; done; cd $W
for a in bpc1t bpc2t bpc3t; do [ -f $BP/transfer2/$a.jsonl ] && { echo "-- $a vs base"; python3 $AN/transfer2.py --compare $a bpbase5g6 | tail -2; }; done
[ -f $BP/transfer2/bpbase5g6_retr1.jsonl ] && { echo "-- retrieval (round-1 data) vs base"; python3 $AN/transfer2.py --compare bpbase5g6_retr1 bpbase5g6 | tail -2; }
echo '```'
echo; echo "## 8. Opus spend (opus_spend.py)"; echo '```'; python3 $W/scripts/opus_spend.py; echo '```'
} > $O 2>&1
echo "wrote $O ($(wc -l < $O) lines)"
