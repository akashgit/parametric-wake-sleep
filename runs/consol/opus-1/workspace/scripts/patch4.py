e = open('build_E.py').read()
old = """            cand = [int(t) for t in np.argsort(-pm)[:200] if int(t) not in digs and pm[t] > cfg.get("s0_pmin", 0.002)]"""
new = """            cand = [int(t) for t in np.argsort(-pm)[:200] if int(t) not in digs and pm[t] > cfg.get("s0_pmin", 0.002)]
            if cfg.get("prose_extra"):
                cand += [int(t) for t in json.load(open(cfg["prose_extra"])) if int(t) not in cand and int(t) not in digs]"""
assert old in e
e = e.replace(old, new); open('build_E.py', 'w').write(e); print("ok")
