import os, sys, subprocess
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
env = dict(os.environ, MODELS="base:Qwen/Qwen3.5-0.8B,construct:final_construct,grad:final_grad,combined:final_combined")
r = subprocess.run([sys.executable, "diag.py", "diag_final.json"], env=env, capture_output=True, text=True)
print("diag rc", r.returncode, r.stdout[-9000:], r.stderr[-2500:] if r.returncode else "", flush=True)
