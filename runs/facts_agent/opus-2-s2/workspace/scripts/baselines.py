"""Reference baselines from train_facts.py, scored with the same probe set / GSM8K harness."""
import os, sys, subprocess, time
os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"
wd = os.path.expanduser("~/wsp/fagent"); os.chdir(wd)
RUNS = [("b_ftdoc", ["ft_doc", "lora", "ckpt_b_ftdoc", "world.json", "--steps", "400"]),
        ("b_cdlogit", ["cd_logit", "lora", "ckpt_b_cdlogit", "world.json", "teacher_s1.json", "--steps", "400"])]
for tag, args in RUNS:
    t0 = time.time()
    r = subprocess.run([sys.executable, "train_facts.py"] + args, capture_output=True, text=True, cwd=wd)
    print(tag, "train rc", r.returncode, "t", round(time.time() - t0), "\n", "\n".join(r.stdout.splitlines()[-4:]), r.stderr[-1500:] if r.returncode else "", flush=True)
    code = (f"import sys,os; sys.path.insert(0,{wd!r}); os.chdir({wd!r}); from evalm import evaluate; "
            f"evaluate('ckpt_{tag}', {tag!r}, gsm_n=1319, world=True)")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=wd)
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(tag)), flush=True)
    if r.returncode != 0: print("EVAL FAILED", r.stderr[-2000:], flush=True)
