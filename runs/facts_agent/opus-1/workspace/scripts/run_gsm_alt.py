import subprocess, os, sys
os.chdir(os.path.expanduser("~/wsp/fagent"))
for m in ["Qwen/Qwen3.5-0.8B", "final_model"]:
    r = subprocess.run([sys.executable, "gsm_alt.py", m], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if "GSM8K" in l)); print(r.stderr[-1500:] if r.returncode else "", flush=True)
