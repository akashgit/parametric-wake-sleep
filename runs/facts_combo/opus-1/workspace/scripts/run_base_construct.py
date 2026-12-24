import os, sys
sys.path.insert(0, os.getcwd())
from evalc import run_sub
run_sub("Qwen/Qwen3.5-0.8B", "base", parts="probe,comp,gsm")
run_sub("Qwen/Qwen3.5-0.8B", "awake", parts="probe", awake=True)
exec(open("run_construct.py").read())
