import json, collections, statistics as st, os, sys
T = [json.loads(l) for l in open("train.jsonl")]
V = [json.loads(l) for l in open("val.jsonl")]
O = [json.loads(l) for l in open("opus_train.jsonl")]
I = json.load(open("index.json"))
G = [json.loads(l) for l in open("general_lean.jsonl")]
print("train", len(T), "val", len(V), "opus", len(O), "index", len(I), "general", len(G))
print("train keys", list(T[0].keys()), "val keys", list(V[0].keys()), "opus keys", list(O[0].keys()), "gen keys", list(G[0].keys()))
print("index sample", list(I.items())[0])
print("opus sample", json.dumps(O[0])[:600])
print("general sample", json.dumps(G[0])[:400])
tf = collections.Counter(t["file"] for t in T); vf = collections.Counter(v["file"] for v in V)
print("train files", len(tf), "val files", len(vf), "overlap", len(set(tf) & set(vf)))
idxf = collections.Counter(x["file"] for x in I.values()); print("index files", len(idxf))
print("val files in index", sum(1 for f in vf if f in idxf))
of = collections.Counter(o["file"] for o in O); print("opus files", len(of), list(of.items())[:10], "overlap w/ train files", len(set(of) & set(tf)), "w/ val files", len(set(of) & set(vf)))
tn = set(t["name"] for t in T)
print("train names in index", sum(1 for n in tn if n in I) / len(tn))
ul = [len(t["used"]) for t in T]; print("train used len mean", st.mean(ul), "median", st.median(ul), "zero", sum(1 for x in ul if x == 0), "max", max(ul))
allused = [u for t in T for u in t["used"]]; uc = collections.Counter(allused)
print("train used pairs", len(allused), "distinct used", len(uc), "in index", sum(1 for u in uc if u in I) / len(uc))
print("top used", uc.most_common(25))
# same-file usage in train
sf = sum(1 for t in T for u in t["used"] if u in I and I[u]["file"] == t["file"]); print("train used same-file frac", sf / len(allused))
sd = sum(1 for t in T for u in t["used"] if u in I and os.path.dirname(I[u]["file"]) == os.path.dirname(t["file"])); print("train used same-dir frac", sd / len(allused))
ni = sum(1 for u in allused if u not in I); print("train used not in index frac", ni / len(allused))
print("not-in-index examples", [u for u in uc if u not in I][:20])
# val
us = [len(v["usable"]) for v in V]; print("val usable size mean", st.mean(us), "min", min(us), "max", max(us))
print("val used len mean", st.mean(len(v["used"]) for v in V))
tot = 0; inus = 0; samef = 0; intrainused = 0; intrainname = 0; inidx = 0; selfin = 0; samedir = 0; good = 0; nu = []
for v in V:
    U = set(v["usable"]); selfin += v["name"] in U
    uu = [u for u in v["used"] if u != v["name"]]
    tot += len(uu); x = [u for u in uu if u in U]; inus += len(x)
    if x: good += 1
    nu.append(len(x))
    for u in x:
        inidx += u in I
        if u in I and I[u]["file"] == v["file"]: samef += 1
        if u in I and os.path.dirname(I[u]["file"]) == os.path.dirname(v["file"]): samedir += 1
        intrainused += u in uc; intrainname += u in tn
print(f"val used (excl self) {tot}, in usable {inus}, goals with >=1 usable used {good}, mean usable-used per goal {st.mean(nu):.2f}")
print(f"of usable-used: in index {inidx/inus:.3f}, same file {samef/inus:.3f}, same dir {samedir/inus:.3f}, used somewhere in train {intrainused/inus:.3f}, is a train goal {intrainname/inus:.3f}")
print("goal itself in usable", selfin)
# are same-file lemmas in usable? which names from val files are in usable
v0 = V[0]; same = [n for n, x in I.items() if x["file"] == v0["file"]]; print("val0 file theorems in index", len(same), "in usable", sum(1 for n in same if n in set(v0["usable"])))
# are val goal names in train names / train used?
print("val goal names that appear as used in train", sum(1 for v in V if v["name"] in uc), "as train goal", sum(1 for v in V if v["name"] in tn))
# val files: theorems in index from val files used in train?
vfiles = set(vf); vfn = set(n for n, x in I.items() if x["file"] in vfiles)
print("index theorems in val files", len(vfn), "used in train", sum(uc[n] for n in vfn), "train goals in val files", sum(1 for t in T if t["file"] in vfiles))
# usable: fraction of index; same across goals in a file?
byf = collections.defaultdict(list)
for v in V: byf[v["file"]].append(v)
diff = sum(1 for f, vs in byf.items() if len(set(tuple(sorted(x["usable"])) for x in vs)) > 1); print("files where usable differs across goals", diff, "/", len(byf))
# usable contents: in index?
print("usable names in index frac", st.mean(sum(1 for u in v["usable"] if u in I) / len(v["usable"]) for v in V))
print("usable names used in train frac", st.mean(sum(1 for u in v["usable"] if u in uc) / len(v["usable"]) for v in V))
print("val sample", json.dumps({k: (v0[k] if k != "usable" else len(v0["usable"])) for k in v0})[:800])
# popularity of usable-used lemmas in train
pops = [uc.get(u, 0) for v in V for u in v["used"] if u in set(v["usable"]) and u != v["name"]]
print("popularity of needed lemmas: zero", sum(1 for p in pops if p == 0) / len(pops), "median", st.median(pops), "mean", st.mean(pops))
# stmt lengths
print("stmt len chars train mean", st.mean(len(t["stmt"]) for t in T), "index mean", st.mean(len(x["stmt"]) for x in I.values()), "max", max(len(x["stmt"]) for x in I.values()))
# name prefixes
print("index top namespaces", collections.Counter(n.split(".")[0] for n in I).most_common(10))
print("file path examples", list(vf)[:10])
