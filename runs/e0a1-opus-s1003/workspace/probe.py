import json, subprocess, sys
# usage: python3 probe.py vecs.json tag  -> runs ./ws probe, appends to log.jsonl
vecs = json.load(open(sys.argv[1])); tag = sys.argv[2]
r = json.loads(subprocess.run(['./ws', 'probe', '--file', sys.argv[1]], capture_output=True, text=True).stdout)
with open('log.jsonl', 'a') as f:
    for v, o in zip(vecs, r['outputs']):
        f.write(json.dumps({'tag': tag, 'vec': v, 'logits': o['logits']}) + '\n')
        l = sorted(o['logits'], reverse=True)
        print(tag, 'argmax', o['argmax'], 'margin %.3f' % (l[0] - l[1]))
print('budget_left', r['budget_left'])
