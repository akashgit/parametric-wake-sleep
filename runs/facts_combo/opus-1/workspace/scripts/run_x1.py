import os, json
os.environ["GSRC"] = "ckpt_g1"; os.environ["CTAG"] = "x1"; os.environ["MAXU"] = "1500"
os.environ["CEXTRA"] = json.dumps({"p_both": 0.3})
exec(open("run_comb.py").read())
