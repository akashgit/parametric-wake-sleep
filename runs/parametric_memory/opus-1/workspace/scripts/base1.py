import sys, os, json, time, collections
sys.path.insert(0, os.getcwd()); from common import *
t0 = time.time()
I = load_index(); names = list(I); pos = {n: i for i, n in enumerate(names)}
T = load("train.jsonl"); V = load("val.jsonl")
# index order == file order? check in train: same-file used lemmas earlier than the goal in index order
a = b = 0
for t in T[:0]:
    for u in t["used"]:
        if I[u]["file"] == t["file"]: a += 1; b += pos[u] < pos[t["name"]]
print(f"same-file used lemmas preceding goal in index order: {b}/{a}")
# contiguous files in index?
runs = sum(1 for i in range(1, len(names)) if I[names[i]]["file"] != I[names[i - 1]]["file"]); print("file runs in index", runs, "files", len(set(x['file'] for x in I.values())))
bm = SparseBM25([I[n]["stmt"] for n in names]); print("bm25 built", time.time() - t0)
def rank_scores(g, s):
    U = [u for u in g["usable"] if u != g["name"]]; idx = np.array([pos[u] for u in U]); sc = s[idx]
    o = np.argsort(-sc, kind="stable"); return [U[i] for i in o]
R = {}; S = {}
for g in V:
    S[g["name"]] = bm.scores(g["stmt"]); R[g["name"]] = rank_scores(g, S[g["name"]])
for k in [1, 5, 10, 20, 50, 100, 200]: print(f"BM25(all-index idf) R@{k}", recall_at(V, R, k))
# per-file idf over usable only
R2 = {}
byf = collections.defaultdict(list)
for g in V: byf[g["file"]].append(g)
for f, gs in byf.items():
    U = gs[0]["usable"]; b2 = SparseBM25([I[u]["stmt"] for u in U])
    for g in gs:
        s = b2.scores(g["stmt"]); o = np.argsort(-s, kind="stable"); R2[g["name"]] = [U[i] for i in o if U[i] != g["name"]]
print("BM25(usable idf) R@10", recall_at(V, R2, 10), "R@50", recall_at(V, R2, 50))
# name + stmt docs
bmn = SparseBM25([n + " " + I[n]["stmt"] for n in names]); R3 = {g["name"]: rank_scores(g, bmn.scores(g["stmt"])) for g in V}
print("BM25(name+stmt) R@10", recall_at(V, R3, 10))
# structure priors
def struct(g, s, a, b, c=0.0):
    U = [u for u in g["usable"] if u != g["name"]]; idx = np.array([pos[u] for u in U]); sc = s[idx].copy()
    gd = os.path.dirname(g["file"])
    sf = np.array([I[u]["file"] == g["file"] for u in U], float); sd = np.array([os.path.dirname(I[u]["file"]) == gd for u in U], float)
    pre = np.array([pos[u] < pos[g["name"]] for u in U], float)
    sc = sc + a * sf + b * sd + c * sf * pre
    o = np.argsort(-sc, kind="stable"); return [U[i] for i in o]
mx = {g["name"]: S[g["name"]].max() + 1e-9 for g in V}
for a, b, c in [(0, 0, 0), (1000, 0, 0), (5, 0, 0), (10, 0, 0), (20, 0, 0), (10, 3, 0), (10, 5, 0), (20, 5, 0), (5, 2, 5), (10, 3, 10), (0, 0, 1000)]:
    print("BM25 + samefile", a, "samedir", b, "sf&before", c, recall_at(V, {g["name"]: struct(g, S[g["name"]], a, b, c) for g in V}, 10))
# same-file-only oracle-ish: rank same file lemmas preceding goal by bm25
print("same-file coverage: frac of targets in same file preceding goal", np.mean([np.mean([I[u]["file"] == g["file"] and pos[u] < pos[g["name"]] for u in targets(g)]) for g in V if targets(g)]))
print("n same-file candidates preceding goal, mean", np.mean([sum(1 for u in g["usable"] if I[u]["file"] == g["file"] and pos[u] < pos[g["name"]]) for g in V]))
# kNN over train goals (usage memory via text)
bt = SparseBM25([t["stmt"] for t in T])
for K, p in [(10, 1), (30, 1), (50, 1), (30, 2)]:
    RK = {}
    for g in V:
        s = bt.scores(g["stmt"]); top = np.argsort(-s)[:K]; vote = collections.Counter()
        for i in top:
            for u in T[i]["used"]: vote[u] += (s[i] / (s[top[0]] + 1e-9)) ** p
        U = [u for u in g["usable"] if u != g["name"]]; sc = np.array([vote.get(u, 0) for u in U])
        RK[g["name"]] = [U[i] for i in np.argsort(-sc, kind="stable")]
    print(f"kNN-goal vote K={K} p={p}", recall_at(V, RK, 10))
print("time", time.time() - t0)
