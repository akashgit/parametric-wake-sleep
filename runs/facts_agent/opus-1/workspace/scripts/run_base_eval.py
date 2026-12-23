import subprocess, os, sys, time
os.chdir(os.path.expanduser("~/wsp/fagent"))
subprocess.run("nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv; python -c 'import vllm,transformers,torch,peft;print(vllm.__version__,transformers.__version__,torch.__version__,peft.__version__)'", shell=True)
t = time.time()
subprocess.run([sys.executable, "myeval.py", "Qwen/Qwen3.5-0.8B", "ev_base_doc.json", "--doc", "--gsm", "250"])
print("t", time.time() - t)
subprocess.run([sys.executable, "myeval.py", "Qwen/Qwen3.5-0.8B", "ev_base_nodoc.json", "--gsm", "250", "--modes", "latent"])
print("t", time.time() - t)
