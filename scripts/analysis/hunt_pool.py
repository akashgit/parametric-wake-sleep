import json, os, collections
BP="runs/bp"; out=[]
for run in ["det1","det2","der1","con1"]:
    L=[r for r in map(json.loads, open(f"{BP}/{run}/teach.jsonl")) if r.get("ok")]
    main={(r["key"],nm) for r in L for nm,_ in r["steps"]}
    first={}; rate=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0]))
    for x in map(json.loads, open(f"{BP}/{run}/steps.jsonl")):
        if str(x["why"]).startswith(("INFRA","EXC")): continue
        c=x["cycle"]; arm="trained" if c is not None and 1<=c<=99 else "frozen" if c is not None and 101<=c<=199 else "retr" if c is not None and 201<=c<=299 else "c0" if c==0 else "other"
        k=(x["key"],x["step"]); rate[k][arm][0]+=x.get("npass",0) or 0; rate[k][arm][1]+=x.get("n",0) or 0
    O={}
    if os.path.exists(f"{BP}/{run}/opus_steps.jsonl"):
        for x in map(json.loads, open(f"{BP}/{run}/opus_steps.jsonl")):
            if str(x.get("why","")).startswith("INFRA"): continue
            O.setdefault((x["key"],x["step"]),[]).append((x["ok"],x.get("rounds"),x.get("src","E6")))
    for k,a in rate.items():
        tr=a["trained"][0]>0; fr=a["frozen"][0]>0 or a["c0"][0]>0
        if tr and not fr:
            out.append(dict(run=run,key=k[0],step=k[1],main=k in main,rates={z:v for z,v in a.items()},opus=O.get(k)))
print(len(out), collections.Counter(o["run"] for o in out))
print("with opus record:", sum(1 for o in out if o["opus"]), "opus failed:", sum(1 for o in out if o["opus"] and not any(z[0] for z in o["opus"])))
for o in out:
    if o["opus"] and not any(z[0] for z in o["opus"]): print(o["run"],o["step"],o["rates"],o["opus"])
json.dump(out,open("runs/bp/hunt/pool_trained_only.json","w"))
