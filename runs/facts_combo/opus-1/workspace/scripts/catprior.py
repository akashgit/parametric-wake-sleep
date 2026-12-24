import os
for f in ["run_build_E5.py", "run_build_E3.py", "run_build_E4.py", "sc_E5.py", "edit_E5.py", "run_sweep_E3.py", "tvals.py"]:
    p = os.path.join("prior/construction_scripts", f)
    print(f"######## {f}\n" + open(p).read())
