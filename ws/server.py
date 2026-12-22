"""The B server. Holds the network in memory, enforces the query budget, and logs every request.

Opus (A) never sees the weights or the seed. It can only reach B through these endpoints:
  /info     public facts about the channel (vector dimension, classes, budget, ...)
  /probe    send vectors and get B's outputs (each vector costs 1 query)
  /pairs    the test pairs (free mode only, used at submit time)
  /submit   final answer, scored once, along with a shuffle ablation
  /shutdown dump the weights to the run dir (only allowed after submission)
"""
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np

from .net import MLP


class State:
    def __init__(self, cfg, seed, run_dir, budget=None):
        self.cfg = cfg
        self.n = cfg["n_symbols"]
        self.k = 2 * self.n - 1  # classes = possible sums 0..2n-2
        assert cfg["sizes"][-1] == self.k, "output size must be 2*n_symbols-1"
        self.net = MLP(cfg["sizes"], seed)
        self.inject = cfg.get("inject_layer", 0)
        self.vec_dim = cfg["sizes"][self.inject]
        self.budget = budget if budget is not None else cfg["budget"]
        self.used = 0
        self.submitted = None
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.log_f = open(self.run_dir / "log.jsonl", "a")
        self.log("start", {"config": cfg, "budget": self.budget})

    def log(self, kind, payload):
        self.log_f.write(json.dumps({"t": time.time(), "kind": kind, "used": self.used, **payload}) + "\n")
        self.log_f.flush()

    def pairs(self):
        return [(a, b) for a in range(self.n) for b in range(self.n)]

    def run(self, vecs):
        V = np.asarray(vecs, dtype=float)
        if V.ndim != 2 or V.shape[1] != self.vec_dim:
            raise ValueError(f"expected a list of vectors of dim {self.vec_dim}, got shape {V.shape}")
        m = self.cfg.get("max_abs")
        if m is not None and np.abs(V).max() > m:
            raise ValueError(f"vector entries must be within [-{m}, {m}]")
        logits, hiddens = self.net.forward(V, self.inject)
        return logits, hiddens

    # ---- endpoints ----
    def info(self, _):
        out = {"mode": self.cfg["mode"], "vec_dim": self.vec_dim, "n_symbols": self.n,
               "n_classes": self.k, "class_meaning": "class c means 'the answer is c'",
               "budget_total": self.budget, "budget_left": self.budget - self.used,
               "observe": self.cfg.get("observe", "output"), "max_abs": self.cfg.get("max_abs"),
               "margin": self.cfg.get("margin", 0.0),
               "scoring": "a pair counts only if B's argmax is a+b AND top logit - runner-up >= margin",
               "submitted": self.submitted is not None}
        if self.cfg["mode"] == "separable":
            out["rule"] = "B receives embed[a] + embed[b]; you choose the embedding table"
        return out

    def probe(self, req):
        vecs = req["vecs"]
        if self.submitted is not None:
            raise ValueError("already submitted")
        if self.used + len(vecs) > self.budget:
            raise ValueError(f"over budget: {self.budget - self.used} queries left, asked for {len(vecs)}")
        logits, hiddens = self.run(vecs)
        self.used += len(vecs)
        res = []
        for i in range(len(vecs)):
            r = {"argmax": int(logits[i].argmax()), "logits": np.round(logits[i], 3).tolist()}
            if self.cfg.get("observe") == "output+hidden" and hiddens:
                r["hidden"] = [np.round(h[i], 3).tolist() for h in hiddens]
            res.append(r)
        self.log("probe", {"vecs": vecs, "argmax": [r["argmax"] for r in res]})
        return {"outputs": res, "budget_left": self.budget - self.used}

    def get_pairs(self, _):
        return {"pairs": self.pairs()}

    def score(self, X, pairs):
        target = np.array([a + b for a, b in pairs])
        logits = self.net.forward(X, self.inject)[0]
        pred = logits.argmax(1)
        # Optional margin: the answer only counts if B is *confident* (top logit beats the runner-up by >= margin).
        top2 = np.sort(logits, 1)[:, -2:]
        confident = (top2[:, 1] - top2[:, 0]) >= self.cfg.get("margin", 0.0)
        pred = np.where(confident, pred, -1)
        return float((pred == target).mean()), pred

    def submit(self, req):
        if self.submitted is not None:
            raise ValueError("already submitted; one submission per run")
        pairs = self.pairs()
        rng = np.random.default_rng(0)
        if self.cfg["mode"] == "separable":
            E = np.asarray(req["embed"], dtype=float)
            if E.shape != (self.n, self.vec_dim):
                raise ValueError(f"embed must be {self.n} x {self.vec_dim}")
            X = np.array([E[a] + E[b] for a, b in pairs])
            self.run(X)  # validates max_abs on the sums
            acc, pred = self.score(X, pairs)
            Ep = E[rng.permutation(self.n)]  # shuffle ablation: permute which symbol gets which word
            acc_shuf, _ = self.score(np.array([Ep[a] + Ep[b] for a, b in pairs]), pairs)
        else:
            X = np.asarray(req["vecs"], dtype=float)
            self.run(X)
            acc, pred = self.score(X, pairs)
            acc_shuf, _ = self.score(X[rng.permutation(len(X))], pairs)
        per_sum = {}
        for (a, b), p in zip(pairs, pred):
            per_sum.setdefault(a + b, []).append(int(p == a + b))
        out = {"accuracy": acc, "shuffle_ablation_accuracy": acc_shuf,
               "chance": 1 / self.k, "queries_used": self.used,
               "per_sum_accuracy": {s: float(np.mean(v)) for s, v in sorted(per_sum.items())}}
        self.submitted = out
        self.log("submit", {"request": req, "result": out})
        (self.run_dir / "result.json").write_text(json.dumps(out, indent=2))
        return out

    def shutdown(self, _):
        if self.submitted is None:
            raise ValueError("submit first; weights stay secret until the run is over")
        self.net.dump(self.run_dir / "B_weights.npz")
        self.log("shutdown", {})
        return {"ok": True, "dumped": str(self.run_dir / "B_weights.npz")}


def serve(cfg, seed, run_dir, port, budget=None):
    state = State(cfg, seed, run_dir, budget)
    routes = {"/info": state.info, "/probe": state.probe, "/pairs": state.get_pairs,
              "/submit": state.submit, "/shutdown": state.shutdown}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0)
            try:
                req = json.loads(body) if body else {}
                out, code = routes[self.path](req), 200
            except KeyError:
                out, code = {"error": f"unknown endpoint {self.path}"}, 404
            except Exception as e:  # report errors to the caller; don't crash the server
                out, code = {"error": str(e)}, 400
            data = json.dumps(out).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
            if self.path == "/shutdown" and code == 200:
                import threading
                threading.Thread(target=httpd.shutdown).start()

        def log_message(self, *a):
            pass

    httpd = HTTPServer(("127.0.0.1", port), H)
    print(f"B server on 127.0.0.1:{port}  run={run_dir}  budget={state.budget}", flush=True)
    httpd.serve_forever()
