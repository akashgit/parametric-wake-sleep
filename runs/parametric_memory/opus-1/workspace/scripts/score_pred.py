"""Score a predict.py output against val positionally (robust to duplicate goal names) + format diagnostics."""
import json, collections, sys
V = [json.loads(l) for l in open("val.jsonl")]
P = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else "pred_val.jsonl")]
print("n val", len(V), "n pred", len(P), "distinct val names", len(set(g["name"] for g in V)))
dup = [n for n, c in collections.Counter(g["name"] for g in V).items() if c > 1]; print("duplicate goal names", len(dup), dup[:3])
bad = 0
for g, p in zip(V, P):
    U = set(g["usable"]) - {g["name"]}
    if p["name"] != g["name"] or len(p["top"]) != min(20, len(U)) or len(set(p["top"])) != len(p["top"]) or not set(p["top"]) <= U:
        bad += 1
        if bad <= 3: print("anomaly:", g["name"], len(p["top"]), len(set(p["top"])), min(20, len(U)), set(p["top"]) <= U)
print("format anomalies", bad)
for k in [1, 5, 10, 20]:
    rs = []
    for g, p in zip(V, P):
        U = set(g["usable"]); t = set(u for u in g["used"] if u in U and u != g["name"])
        if not t: continue
        top = [x for x in p["top"] if x != g["name"]][:k]; rs.append(len(set(top) & t) / len(t))
    print(f"predict.py VAL usable R@{k} = {sum(rs) / len(rs):.4f} over {len(rs)} goals")
