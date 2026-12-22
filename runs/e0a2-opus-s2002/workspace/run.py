import json,subprocess,sys
# usage: run.py in.json out.json  -- probes vectors in in.json, saves outputs
r=subprocess.run(['./ws','probe','--file',sys.argv[1]],capture_output=True,text=True)
open(sys.argv[2],'w').write(r.stdout)
d=json.loads(r.stdout)
print('argmax',[o['argmax'] for o in d['outputs']])
print(r.stderr[:500])
