import os, runpy
os.environ["CANDS"] = "v8,v7"
runpy.run_path("a8.py", run_name="__main__")   # a8.py uploaded with `opq2 put`
