import json,subprocess,sys,numpy as np
np.set_printoptions(linewidth=200,precision=2,suppress=True)
def probe(vecs,tag):
    vecs=[list(map(float,v)) for v in vecs]
    json.dump(vecs,open(f"q_{tag}.json","w"))
    out=subprocess.run(["./ws","probe","--file",f"q_{tag}.json"],capture_output=True,text=True).stdout
    r=json.loads(out); json.dump(r,open(f"r_{tag}.json","w"))
    L=np.array([o["logits"] for o in r["outputs"]]); print("budget",r["budget_left"]); return L
def load(tag):
    return np.array(json.load(open(f"q_{tag}.json"))), np.array([o["logits"] for o in json.load(open(f"r_{tag}.json"))["outputs"]])
