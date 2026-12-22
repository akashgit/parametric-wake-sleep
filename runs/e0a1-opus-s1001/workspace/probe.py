import json, subprocess, sys
# usage: python3 probe.py vecs.json  -> appends {vec, logits} to log.jsonl, prints summary
vecs = json.load(open(sys.argv[1]))
out = subprocess.run(["./ws", "probe", "--file", sys.argv[1]], capture_output=True, text=True)
res = json.loads(out.stdout)
with open("log.jsonl", "a") as f:
    for v, r in zip(vecs, res["outputs"]):
        f.write(json.dumps({"vec": v, "logits": r["logits"]}) + "\n")
for r in res["outputs"]:
    l = sorted(r["logits"], reverse=True)
    print(r["argmax"], round(l[0] - l[1], 3))
