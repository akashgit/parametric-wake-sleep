e = open('build_E.py').read()
old = """    T = Sm & ~dp
    XT = rms(Hm[T] + alpha * f) * w22"""
new = """    T = Sm & ~dp
    if s == "Sb":
        # least-norm residual change: raise ' =' by c, lower newline/punctuation continuations by c, digits unchanged
        Eu = m.lm_head.weight.detach().numpy().astype(np.float64); wf = 1 + m.model.norm.weight.detach().numpy()
        up_t = [283]
        down_t = [tok.convert_tokens_to_ids(x) for x in ["ĊĊ", "Ċ", ".", "?", ",", "Ġ(", ":", "Ġis", "Ġ$", "$"]]
        digs = [tok.convert_tokens_to_ids(str(dd)) for dd in range(10)]
        print("   Sb raises", [tok.decode([t]) for t in up_t], "lowers", [tok.decode([t]) for t in down_t])
        Sset = up_t + down_t + digs; ES = Eu[Sset]; c = cfg.get("sb_c", 6.0)
        b = np.array([c] * len(up_t) + [-c] * len(down_t) + [0.0] * len(digs))
        y = ES.T @ np.linalg.solve(ES @ ES.T + 1e-6 * np.eye(len(Sset)), b)
        rr = np.linalg.norm(Hm[T], axis=1).mean() / np.sqrt(1024)
        delta = rr * y / wf; cons = float("nan")
        print(f"   Sb delta |.|={np.linalg.norm(delta):.2f} rms est {rr:.3f}")
    XT = rms(Hm[T] + alpha * f) * w22"""
assert old in e
e = e.replace(old, new); open('build_E.py', 'w').write(e); print("ok")
