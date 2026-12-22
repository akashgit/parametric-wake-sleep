"""E0c activation-only server: B's weights stay here. The agent probes hidden activations and submits a patch.

  python3 e0c/server.py B.npz RUN_DIR PORT [BUDGET]
  agent:  e0c info | probe --file vecs.json | submit --file patch.json
"""
import json, sys, time, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from common import load, forward, score, edit_stats, D, K

P0 = load(sys.argv[1]); run = Path(sys.argv[2]); run.mkdir(parents=True, exist_ok=True)
port = int(sys.argv[3]); budget = int(sys.argv[4]) if len(sys.argv) > 4 else 300
max_units = int(sys.argv[5]) if len(sys.argv) > 5 else 64
state = {"used": 0, "submitted": None}
log = open(run / "log.jsonl", "a")


def L(kind, **kw):
    log.write(json.dumps({"t": time.time(), "kind": kind, "used": state["used"], **kw}) + "\n"); log.flush()


def apply_patch(patch):
    P = {k: v.copy() for k, v in P0.items()}
    for name, entries in (patch.get("delta") or {}).items():
        for e in entries:
            if name == "W0": P["W0"][int(e[0]), int(e[1])] += e[2]
            elif name == "W1": P["W1"][int(e[0]), int(e[1])] += e[2]
            elif name in ("b0", "b1"): P[name][int(e[0])] += e[1]
            else: raise ValueError(f"unknown delta {name}")
    au = patch.get("add_units")
    if au:
        w_in, b, w_out = np.asarray(au["w_in"], float), np.asarray(au["b"], float), np.asarray(au["w_out"], float)
        if not (w_in.shape[1] == D and w_out.shape[1] == K and len(w_in) == len(b) == len(w_out) <= max_units):
            raise ValueError(f"add_units shapes: w_in k x 21, b k, w_out k x 19, k <= {max_units}")
        P["W0"] = np.hstack([P["W0"], w_in.T]); P["b0"] = np.concatenate([P["b0"], b]); P["W1"] = np.vstack([P["W1"], w_out])
    return P


def info(_):
    return {"input": "21-d: onehot(a) | onehot(b) | op", "hidden": 64, "classes": 19,
            "max_new_units": max_units, "budget_total": budget, "budget_left": budget - state["used"], "submitted": state["submitted"] is not None}


def probe(req):
    V = np.asarray(req["vecs"], float)
    if V.ndim != 2 or V.shape[1] != D: raise ValueError("vecs must be a list of 21-d vectors")
    if state["submitted"]: raise ValueError("already submitted")
    if state["used"] + len(V) > budget: raise ValueError(f"over budget ({budget - state['used']} left)")
    logits, H = forward(P0, V, hidden=True); state["used"] += len(V)
    L("probe", vecs=V.tolist())
    return {"outputs": [{"hidden": np.round(H[i], 4).tolist(), "logits": np.round(logits[i], 4).tolist(),
                         "argmax": int(logits[i].argmax())} for i in range(len(V))], "budget_left": budget - state["used"]}


def submit(req):
    if state["submitted"]: raise ValueError("already submitted")
    P = apply_patch(req["patch"])
    out = {**score(P), **edit_stats(P0, P), "queries_used": state["used"]}
    state["submitted"] = out
    np.savez(run / "edited.npz", **P); (run / "result.json").write_text(json.dumps(out, indent=2))
    L("submit", patch=req["patch"], result=out)
    return out


routes = {"/info": info, "/probe": probe, "/submit": submit}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0)
        try:
            out, code = routes[self.path](json.loads(body) if body else {}), 200
        except Exception as e:
            out, code = {"error": str(e)}, 400
        data = json.dumps(out).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(data)
        if self.path == "/submit" and code == 200:
            threading.Thread(target=httpd.shutdown).start()

    def log_message(self, *a): pass


httpd = HTTPServer(("127.0.0.1", port), H)
print(f"E0c server port {port} budget {budget}", flush=True)
httpd.serve_forever()
