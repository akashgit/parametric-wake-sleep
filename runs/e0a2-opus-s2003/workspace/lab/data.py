import json, numpy as np
PAIRS = [("z.json", None), ("basis.json", "basis_out.json"), ("wline.json", "wline_out.json"),
         ("d31_sums.json", "d31_out.json"), ("rand6.json", "rand6_out.json"),
         ("rand200.json", "rand200_out.json")]
EXTRA = "extra_pairs.json"  # list of [in, out] added later
def load(exclude=()):
    import os
    pairs = list(PAIRS)
    if os.path.exists(EXTRA):
        pairs += [tuple(p) for p in json.load(open(EXTRA))]
    X, Y = [], []
    for i, o in pairs:
        if i in exclude: continue
        if o is None:
            X.append([0.0] * 32)
            Y.append([-0.141, 0.055, -0.043, -0.049, 0.15, -0.007, 0.001, 0.274, 0.157, -0.142, -0.019, -0.057, -0.022, -0.02, 0.139, -0.014, 0.11, 0.111, -0.015])
            continue
        xs = json.load(open(i)); ys = json.load(open(o))["outputs"]
        X += xs; Y += [y["logits"] for y in ys]
    return np.array(X, float), np.array(Y, float)
