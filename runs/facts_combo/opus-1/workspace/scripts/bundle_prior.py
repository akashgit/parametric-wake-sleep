import os, shutil
os.makedirs("x", exist_ok=True)
shutil.copy("prior/gradient_report.md", "p_gradient_report.md")
shutil.copy("prior/construction_report.md", "p_construction_report.md")
with open("p_grad_bundle.txt", "w") as out:
    for f in sorted(os.listdir("prior/gradient_scripts")):
        out.write(f"\n\n######## {f}\n" + open(os.path.join("prior/gradient_scripts", f)).read())
with open("p_cons_bundle.txt", "w") as out:
    for f in ["README", "common.py", "lib.py", "build_lk23b.py", "build_lk23.py", "lookup_data.py", "lookup_data2.py", "lookup_final.py", "solve.py", "keyid.py", "mk_eval.py", "score_eval.py"]:
        out.write(f"\n\n######## {f}\n" + open(os.path.join("prior/construction_scripts", f)).read())
print("ok")
