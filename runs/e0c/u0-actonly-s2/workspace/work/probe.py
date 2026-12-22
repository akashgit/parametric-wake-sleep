import json, subprocess, sys
# usage: python3 work/probe.py in.json out.json
inp, out = sys.argv[1], sys.argv[2]
r = subprocess.run(['./e0c', 'probe', '--file', inp], capture_output=True, text=True)
open(out, 'w').write(r.stdout)
print(r.stdout[:600]); print(r.stderr[:600])
