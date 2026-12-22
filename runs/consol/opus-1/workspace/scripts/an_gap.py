import json, numpy as np
NPZ = open("an_r4_args.txt").read().strip()
meta = json.load(open("read4_meta.json"))
Z = np.load(NPZ); lens = Z["lens"]; offs = np.concatenate([[0], np.cumsum(lens)])
Zb = np.load("read_r2.npz")
sites = {"S1(q1 last)": ("q1", -1), "S2(q2 last)": ("q2", -1), "S1 in q2": ("q2", -2)}
layers = [int(k[1:]) for k in Z.files if k.startswith("L")]
for nm, (kind, rel) in sites.items():
    idx_d = [i for i, mt in enumerate(meta) if mt["kind"] == kind and mt["def"] == 1]
    print(nm)
    for L in layers:
        H = Z[f"L{L}"].astype(np.float32)
        G = np.stack([H[offs[i+1] + rel] - H[offs[i+2] + rel] for i in idx_d])
        g = G.mean(0)
        print("  L%d |gap def-edit|=%.2f  |h|=%.2f cos-consistency=%.2f" % (L, np.linalg.norm(g), np.linalg.norm(H[offs[idx_d[0]+2] + rel]), np.mean(G @ g / np.linalg.norm(G, axis=1) / np.linalg.norm(g))))
