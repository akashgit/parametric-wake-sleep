"""Routing optimisation with full receiver contexts (designed '-' run receiver vectors at layer-1 input)."""
import numpy as np
R = np.sqrt(128.); Cc = np.eye(128) - 1/128
def unit(v): v = Cc @ v; return v / np.linalg.norm(v)
class Router:
    def __init__(self, sd, Wo1_unused=None):
        self.wl, self.bl = sd['blocks.1.ln1.weight'], sd['blocks.1.ln1.bias']
        W1, B1 = sd['blocks.1.qkv.weight'], sd['blocks.1.qkv.bias']
        self.Wq, self.Wk, self.bq = W1[:128], W1[128:256], B1[:128]
        # A_h: x_hat -> detector  (affine): d = Cc wl*Wk^T (Wq (R wl x + bl) + bq) * R/sqrt32
        self.A, self.c = [], []
        for h in range(4):
            sl = slice(32*h, 32*h+32)
            M = (Cc @ (self.wl[:, None] * self.Wk[sl].T)) * R / np.sqrt(32)
            self.A.append(M @ self.Wq[sl] @ np.diag(R * self.wl)); self.c.append(M @ (self.Wq[sl] @ self.bl + self.bq[sl]))
    def dets(self, xhat):  # xhat: (n,128) unit rows -> (4, n, 128)
        return np.array([xhat @ self.A[h].T + self.c[h] for h in range(4)])
    Xnat = None
    natpad = 0.0
    zscale = 1.0
    mu = 0.0
    lam = 0.3
    def evaluate(self, r, ctx, MR, extra, lam=None, Z=None, detail=False):
        lam = self.lam if lam is None else lam
        """ctx: list of (j, base vector) ; receiver vector = base + MR r + extra[j]"""
        X = np.array([unit(b + MR * r + extra[j]) for j, b in ctx])
        Dt = self.dets(X)                      # (4, n, 128)
        if Z is None:
            Dm = Dt.mean(1)
            Z = []
            for h in range(4):
                others = np.array([Dm[k] for k in range(4) if k != h]).T
                Q = np.linalg.qr(others)[0]
                p = Dm[h] - Q @ (Q.T @ Dm[h])
                p = (1 - self.mu) * p / np.linalg.norm(p) + self.mu * Dm[h] / np.linalg.norm(Dm[h])
                Z.append(unit(p / np.linalg.norm(p) - lam * sum(Dm[k] / np.linalg.norm(Dm[k]) for k in range(4) if k != h)))
        Zm = np.array(Z)
        js = np.array([j for j, _ in ctx])
        worst = 1e9; per = []; natm = []
        for h in range(4):
            Sz = Dt[h] @ Zm.T * self.zscale    # (n, 4) scores to sources (beacon fraction of source norm)
            Sx = Dt[h] @ X.T                   # (n, n) scores to receiver keys
            Sn = (Dt[h] @ self.Xnat.T).max(1) if self.Xnat is not None else np.full(len(ctx), -1e9)
            for i in range(len(ctx)):
                comp = [Sz[i, k] for k in range(4) if k != h]
                comp += [Sx[i, i2] for i2 in range(len(ctx)) if js[i2] < js[i]] + [Sx[i, i]]
                m = Sz[i, h] - max(max(comp), Sn[i] + self.natpad); per.append(m); worst = min(worst, m)
                natm.append(Sz[i, h] - Sn[i])
        if detail: return worst, Z, np.array(per), np.array(natm)
        return worst, Z, np.array(per)
    def optimise(self, r0, ctx, MR, extra, iters=3000, seed=0):
        rng = np.random.default_rng(seed)
        r = unit(r0); cur = self.evaluate(r, ctx, MR, extra)[0]; step = 0.2
        for it in range(iters):
            r2 = unit(r + step * rng.normal(size=128) / np.sqrt(128))
            v = self.evaluate(r2, ctx, MR, extra)[0]
            if v > cur: r, cur = r2, v
            if it % 1000 == 999: step *= 0.5
        return r, cur
