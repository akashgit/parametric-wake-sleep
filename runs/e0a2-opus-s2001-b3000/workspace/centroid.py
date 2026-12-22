import numpy as np, torch
from step import alldata
from lpgen import PAIRS
N=19
def centroid_matrix():
    # mu_c = mean over pairs (a,b) ordered with a+b=c of (e_a+e_b) = (2/n_c) sum_{a in range} e_a
    M=np.zeros((N,10))
    for c in range(N):
        A=[a for a in range(10) if 0<=c-a<=9]
        for a in A: M[c,a]+=2/len(A)
    return M
def solve_embed(mu):
    M=centroid_matrix()
    E,res,rk,sv=np.linalg.lstsq(M,mu,rcond=None)
    return E, M
def class_centroids(X,Y,minconf=0.0):
    am=Y.argmax(1); s=np.sort(Y,1); g=s[:,-1]-s[:,-2]
    mu=np.array([X[(am==c)&(g>=minconf)].mean(0) for c in range(N)])
    return mu
def pair_pts(E): return np.array([E[a]+E[b] for a,b in PAIRS])
