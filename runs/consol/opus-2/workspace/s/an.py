import json, collections, subprocess, sys
tag, inp = sys.argv[1], sys.argv[2]
out = subprocess.run(["ssh", "gpu-host", "opq", "get", f"gen_{tag}.json"], capture_output=True, text=True).stdout
open(f"gen_{tag}.json", "w").write(out)
it = json.load(open(inp)); r = json.load(open(f"gen_{tag}.json"))
acc = collections.defaultdict(list)
for i, x in zip(it, r): acc[i['k']].append(bool(x.get('correct')))
for k, v in acc.items(): print(k, round(sum(v)/len(v), 3), len(v))
nex = int(sys.argv[3]) if len(sys.argv) > 3 else 3
for k in acc:
    ex = [(i, x) for i, x in zip(it, r) if i['k'] == k][:nex]
    for i, x in ex: print(k, repr(i['prompt'][-50:]), i.get('answer'), '->', repr(x['text'][:160]))
