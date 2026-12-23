import os, runpy
os.environ["G"] = "g3v5"; os.environ["SHOW"] = "2"
runpy.run_path("scripts/" + sorted(f for f in os.listdir("scripts") if f.endswith("_sum3.py"))[-1])
