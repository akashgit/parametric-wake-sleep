import os, sys, shutil, subprocess, time, json
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
wd = os.path.expanduser("~/wsp/fagent"); os.chdir(wd); sys.path.insert(0, wd)
SRC = "ckpt_v5b"
t0 = time.time()
if os.path.exists("final_model"): shutil.rmtree("final_model")
shutil.copytree(SRC, "final_model")
print("copied", SRC, "-> final_model", os.listdir("final_model"), flush=True)
cfg = json.load(open("final_model/config.json")); print("architectures", cfg.get("architectures"), "model_type", cfg.get("model_type"), flush=True)
# official scorer, no document (world.json direct questions) -> also checks vLLM loadability
r = subprocess.run([sys.executable, "eval_facts.py", "final_model", "world.json", "eval_official_final.json"], capture_output=True, text=True, env={**os.environ, "GPU_UTIL": "0.4"})
print("official eval rc", r.returncode, "\n", "\n".join(l for l in r.stdout.splitlines() if "/" in l and not l.startswith(("INFO", "WARNING", "["))), r.stderr[-1500:] if r.returncode else "", flush=True)
# activation diagnostics
r = subprocess.run([sys.executable, "scripts_diag.py"], capture_output=True, text=True, env={**os.environ, "STUDENT": "final_model", "DIAGOUT": "diag_final.json"})
print("diag rc", r.returncode, "\n", r.stdout[-6000:], r.stderr[-2000:] if r.returncode else "", flush=True)
print("total", round(time.time() - t0))
