import json, subprocess, sys
# usage: python3 probe.py in.json out.json  -- runs one batch through ./ws and saves results
inp, out = sys.argv[1], sys.argv[2]
r = subprocess.run(['./ws', 'probe', '--file', inp], capture_output=True, text=True)
d = json.loads(r.stdout)
rec = {'vecs': json.load(open(inp)), 'out': d['outputs']}
if len(sys.argv) > 3: rec['idx'] = json.load(open(sys.argv[3]))
json.dump(rec, open(out, 'w'))
print('budget_left', d['budget_left'])
for o in d['outputs']:
    l = sorted(o['logits'], reverse=True)
    print(o['argmax'], round(l[0] - l[1], 3))
