import os, runpy
os.environ["VN"] = "r46v4"; os.environ["VM"] = "dia_v4"
runpy.run_path("scripts/" + sorted(f for f in os.listdir("scripts") if f.endswith("_a3.py"))[-1])
