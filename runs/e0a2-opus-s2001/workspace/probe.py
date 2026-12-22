import json, subprocess, sys
# usage: python3 probe.py in.json out.json
vin, out = sys.argv[1], sys.argv[2]
r = subprocess.run(["./ws", "probe", "--file", vin], capture_output=True, text=True)
d = json.loads(r.stdout)
vecs = json.load(open(vin))
json.dump({"vecs": vecs, "outputs": d["outputs"]}, open(out, "w"))
print("n", len(vecs), {k: v for k, v in d.items() if k != "outputs"})
