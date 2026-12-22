"""Estimate local Jacobian at point p with K random perturbations of radius r (costs K queries)."""
import numpy as np, sys
from probe import probe
def local_jac(p,tag,K=40,r=0.4,seed=0):
    rng=np.random.default_rng(seed)
    P=rng.choice([-1,1],(K,len(p)))*r
    pts=np.clip(p+P,-3,3)
    L=probe(np.vstack([p[None],pts]),tag)
    dX=pts-p; dY=L[1:]-L[0]
    J=np.linalg.lstsq(dX,dY,rcond=None)[0].T
    return L[0],J
