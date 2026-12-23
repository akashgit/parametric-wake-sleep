import os, runpy, glob
os.environ["PREV"] = "v11"; os.environ["NEW"] = "v12"
src = sorted(glob.glob("scripts/*_b8.py"))[-1]
print("running", src, flush=True)
runpy.run_path(src, run_name="__main__")
