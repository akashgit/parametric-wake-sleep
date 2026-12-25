"""mem_server.py PORT -- serves the Opus-designed parametric memory (Exp E: be2 bi-encoder + kNN usage + priors + rr3 reranker)
POST /recall {"goal": text, "file": rel, "usable": [names], "k": 15} -> {"top": [names]}"""
import os, sys, json, time, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from common import SparseBM25, load
from be_lib import load_model, tokenize, qtext, dtext, embed_all
from hyb_lib import Ctx, goal_features
from rr_lib import Reranker, ptext, ptok
P = lambda p: p if os.path.isabs(p) else os.path.join(HERE, p)
cfg = json.load(open(P("predict_config.json.final")))
I = json.load(open(P("index.json"))); names = list(I); pos = {n: i for i, n in enumerate(names)}
M = load(P("train.jsonl")) + [o for o in load(P("opus_train.jsonl")) if o["used"]]
M = [m for m in M if all(u in I for u in m["used"])]
be = P(cfg["be_run"]); bcfg = json.load(open(f"{be}/train_log.json"))["cfg"]; ML = bcfg.get("max_len", 384)
tok, bmodel = load_model(bcfg.get("base"), adapter=f"{be}/adapter")
PAD = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
t0 = time.time()
ecache = P("runs/mem_server_E.npy")
if os.path.exists(ecache) and np.load(ecache, mmap_mode="r").shape[0] == len(names): E = np.load(ecache)
else: E = embed_all(bmodel, tokenize(tok, [dtext(n, I[n]) for n in names], ML), PAD).float().cpu().numpy(); np.save(ecache, E)
MQ = np.load(f"{be}/mem_q.npy").astype(np.float32)
assert MQ.shape[0] == len(M)
ctx = Ctx(names, I, E, MQ, [m["used"] for m in M], SparseBM25([I[n]["stmt"] for n in names]))
rr = P(cfg["rr_run"]); rmodel = Reranker(train=False, adapter=f"{rr}/adapter"); rmodel.head.load_state_dict(torch.load(f"{rr}/head.pt"))
W = np.array(cfg["w_stage1"], dtype=np.float32); K = cfg.get("K", 30); A = cfg["alpha"]
print(f"ready in {time.time()-t0:.0f}s; {len(names)} names", flush=True)
LOCK = threading.Lock()

def recall(goal, file, usable, k=15):
    g = {"name": "?goal", "stmt": goal, "file": file}
    al = np.array([pos[u] for u in dict.fromkeys(usable) if u in pos], dtype=np.int64)
    if len(al) == 0: return []
    with LOCK, torch.no_grad():
        gq = embed_all(bmodel, tokenize(tok, [qtext(g)], ML), PAD).float().cpu().numpy()[0]
        ci, Fm = goal_features(ctx, g, gq, al)
        s = Fm @ W; o = np.argsort(-s, kind="stable"); ci, s = ci[o], s[o]
        sc = rmodel.score(ptok(rmodel.tok, [ptext(g, names[i], I, pos, ctx.pop.get(names[i], 0)) for i in ci[:K]])).numpy()
    f = s[:K] + A * sc; o = np.argsort(-f, kind="stable")
    return ([names[i] for i in ci[:K][o]] + [names[i] for i in ci[K:]])[:k]

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            out = {"top": recall(q["goal"], q.get("file", "?"), q["usable"], q.get("k", 15))}; code = 200
        except Exception as e: out = {"error": repr(e)}; code = 500
        b = json.dumps(out).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass

ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1])), H).serve_forever()
