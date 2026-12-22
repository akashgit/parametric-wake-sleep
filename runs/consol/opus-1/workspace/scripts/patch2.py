e = open('build_E.py').read()
old = """        delta = (Hb[offb[np.array(P0) + 1] - 1].mean(0) - Hb[offb[np.array(P1) + 1] - 1].mean(0)) * cfg.get("s0_scale", 1.0)
        cons = float("nan")"""
new = """        delta = (Hb[offb[np.array(P0) + 1] - 1].mean(0) - Hb[offb[np.array(P1) + 1] - 1].mean(0)) * cfg.get("s0_scale", 1.0)
        cons = float("nan")
        if cfg.get("s0_mode") == "unembed":
            # least-norm residual change that lowers prose-opening tokens by c nats and leaves every digit logit unchanged
            Eu = m.lm_head.weight.detach().numpy().astype(np.float64); wf = 1 + m.model.norm.weight.detach().numpy()
            H23b = Zb["L23"].astype(np.float32)
            lg = H23b[offb[np.array(P1) + 1] - 1] @ Eu.T; lg -= lg.max(1, keepdims=True); pr = np.exp(lg); pr /= pr.sum(1, keepdims=True)
            pm = pr.mean(0)
            digs = [tok.convert_tokens_to_ids(str(dd)) for dd in range(10)]
            cand = [int(t) for t in np.argsort(-pm)[:200] if int(t) not in digs and pm[t] > cfg.get("s0_pmin", 0.002)]
            print("   prose tokens suppressed:", [(tok.decode([t]), round(float(pm[t]), 3)) for t in cand])
            Sset = cand + digs
            ES = Eu[Sset]
            b = np.array([-cfg.get("s0_c", 6.0)] * len(cand) + [0.0] * len(digs))
            y = ES.T @ np.linalg.solve(ES @ ES.T + 1e-6 * np.eye(len(Sset)), b)
            r22 = np.linalg.norm(Hb[offb[np.array(P1) + 1] - 1], axis=1).mean() / np.sqrt(1024)
            delta = r22 * y / wf
            print(f"   unembed S0 delta |.|={np.linalg.norm(delta):.2f} (rms est {r22:.3f}); check prose dz {(Eu[cand] @ (wf * delta / r22)).mean():.2f} digit dz max {np.abs(Eu[digs] @ (wf * delta / r22)).max():.4f}")"""
assert old in e
e = e.replace(old, new); open('build_E.py', 'w').write(e); print("ok")
