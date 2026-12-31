import sys, os, re, json
xdir, hdir, out = sys.argv[1:4]
parts, index, line = ["import Mathlib\n\n"], [], 3
def add(tag, txt):
    global line
    body = re.sub(r"^import\s+\S+\s*$", "", txt, flags=re.M).strip("\n") + "\n\n"
    index.append((tag, line, line + body.count("\n") - 1)); parts.append(body); line += body.count("\n")
for i in range(1, 101):
    add(f"X-{i}", open(os.path.join(xdir, f"{i}.lean")).read())
for i in range(1, 101):
    t = open(os.path.join(hdir, f"{i}.lean")).read()
    add(f"H-{i}", f"namespace FATEH{i}\n" + re.sub(r"^import\s+\S+\s*$", "", t, flags=re.M).strip("\n") + f"\nend FATEH{i}\n")
open(out, "w").write("".join(parts)); json.dump(index, open(out + ".idx.json", "w"))
print(line, "lines")
