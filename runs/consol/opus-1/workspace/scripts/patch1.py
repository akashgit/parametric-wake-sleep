s = open('build_S0.py').read()
s = s.replace('np.savez(cfg["out"], act_all=act / mean_act,', 'np.savez(cfg["out"], mean_act=mean_act, act_all=act / mean_act,')
open('build_S0.py', 'w').write(s)
e = open('build_E.py').read()
old = """        ds += [alpha * flags[s] / 8 / 1.0 * float(np.load(cfg["s0file"])["down"][0][0] * 0 + 1)] * 2
        # S0 down: flag scaled so that mean target activation -> alpha*flag  (act_all is normalised to mean 1 at targets;
        # raw neuron act at targets = mean_act*8 ... handled via 'scale' below)
        continue"""
new = """        ds += [alpha * flags[s] / (8 * float(S0z["mean_act"]))] * 2   # mean target output = alpha * flag
        print(f"L14 S0: AND-detector from {cfg['s0file']}; leak (relative flag amplitude) off-target max {np.abs(S0z['act_all'][~g14['SITES']['S0']]).max():.3f}")
        continue"""
assert old in e
e = e.replace(old, new)
old = """    T = Sm & ~dp
    XT = rms(Hm[T] + alpha * f) * w22
    # non-targets: unflagged, plus (worst case) positions carrying a *different* site's flag
    others = [rms(Hm[g22["SITES"][s2] & ~dp] + alpha * flags[s2]) * w22 for s2 in SITE_LIST if s2 != s and (g22["SITES"][s2] & ~dp).any()]
    XO = np.concatenate([X22[~T]] + others)"""
new = """    T = Sm & ~dp
    XT = rms(Hm[T] + alpha * f) * w22
    # non-targets: unflagged, plus (worst case) positions carrying a *different* site's flag
    others = [rms(Hm[g22["SITES"][s2] & ~dp] + alpha * flags[s2]) * w22 for s2 in SITE_LIST if s2 != s and (g22["SITES"][s2] & ~dp).any()]
    if s == "S0":
        amp = S0z["act_all"]           # exact relative flag amplitude at every position (same texts/positions as read5)
        XT = rms(Hm[T] + alpha * amp[T][:, None] * f) * w22
        X22o = rms(Hm[~T] + alpha * amp[~T][:, None] * f) * w22
        XO = np.concatenate([X22o] + others)
    else:
        XO = np.concatenate([X22[~T]] + others)"""
assert old in e
e = e.replace(old, new)
open('build_E.py', 'w').write(e)
print("ok")
