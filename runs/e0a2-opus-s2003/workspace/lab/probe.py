"""python3 probe.py in.json out.json : probe vectors via ./ws, save output, print summary"""
import sys, json, subprocess, numpy as np
ROOT = "/Users/USER/frontier-math/wake-sleep/workspaces/e0a2-opus-s2003"
r = subprocess.run([ROOT + "/ws", "probe", "--file", ROOT + "/lab/" + sys.argv[1]],
                   cwd=ROOT, capture_output=True, text=True)
out = json.loads(r.stdout)
json.dump(out, open(ROOT + "/lab/" + sys.argv[2], "w"))
print("budget_left", out.get("budget_left"), out.get("error", ""))
for i, o in enumerate(out.get("outputs", [])):
    l = np.array(o["logits"]); srt = np.sort(l)
    print(i, "argmax", o["argmax"], "gap %.3f" % (srt[-1] - srt[-2]), np.round(l, 2).tolist())
