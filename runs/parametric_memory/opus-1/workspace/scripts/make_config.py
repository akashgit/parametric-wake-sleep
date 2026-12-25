"""Write predict_config.json from the dev-tuned results, then run the end-to-end val check (run_pred.py)."""
import json, os, sys, subprocess
CF = json.load(open("mk_cfg.json"))
h = json.load(open(f"runs/{CF['be']}/hybrid_results.json")); s = json.load(open(f"runs/{CF['rr']}/stage2_results{CF.get('tag', '')}.json"))
if CF.get("mode", "hybrid") == "hybrid":
    w = h["HYBRID all"]["w"]; a = s["hybrid top-K -> hybrid + a*reranker"]["alpha"]
else:
    w = h["dense+kNN+struct+pop (model+structure, no BM25)"]["w"]; a = s["MODEL-ONLY: model top-K -> model + a*reranker"]["alpha"]
cfg = {"be_run": f"runs/{CF['be']}", "w_stage1": w, "feats": ["d", "knn", "b", "sfp", "sd", "pop", "near"], "rr_run": f"runs/{CF['rr']}", "alpha": a, "K": CF.get("K", 30)}
json.dump(cfg, open("predict_config.json", "w"), indent=1); print("predict_config.json:", json.dumps(cfg))
r = subprocess.run([sys.executable, "run_pred.py"], capture_output=True, text=True); print(r.stdout[-6000:]); print(r.stderr[-3000:])
