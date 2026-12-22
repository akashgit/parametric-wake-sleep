"""Cost to addition of projecting MLP0's output (and optionally layer-1 attention output) off subsets of the null space Z
of the '+' pre-MLP0 residual."""
from common import *

def null_space(m, n=20000, seed=3, tol=1e-2):
    _, _, sp = data(n, seed=seed)
    with torch.no_grad():
        x = m.tok(sp[:, :11]) + m.pos(torch.arange(11)); y = x + m.blocks[0].attn(x)
    Y = y.reshape(-1, 128).double()
    U_, s, Vh = torch.linalg.svd(Y, full_matrices=False)
    Z = Vh[s < tol * 1.0].T
    return Z, s

def rank_by_mlp0(m, Z, n=4000, seed=4):
    """order Z-directions by MLP0 output energy (and its mean) under '+'"""
    _, _, sp = data(n, seed=seed)
    o = []
    with torch.no_grad():
        x = m.tok(sp[:, :11]) + m.pos(torch.arange(11)); y = x + m.blocks[0].attn(x)
        mo = m.blocks[0].out(torch.relu(m.blocks[0].fc(m.blocks[0].ln2(y))))
    Mo = mo.reshape(-1, 128).double() @ Z
    C = Mo.T @ Mo / len(Mo)
    ev, V = torch.linalg.eigh(C)
    return Z @ V, ev

if __name__ == '__main__':
    m = loadB()
    Z, s = null_space(m)
    print('null dim', Z.shape[1])
    Zr, ev = rank_by_mlp0(m, Z)
    np.set_printoptions(linewidth=200, precision=4)
    print('MLP0 rms output along ordered Z dirs:', ev.clamp(min=0).sqrt().numpy())
    _, _, sp = data(3000, seed=5)
    with torch.no_grad(): ref = m(sp[:, :11])[:, 7:]
    for k in (8, 16, 20, 26):
        for L1 in (False, True):
            sd = {kk: v.clone() for kk, v in m.state_dict().items()}
            Zk = Zr[:, :k]; P = torch.eye(128, dtype=torch.float64) - Zk @ Zk.T
            sd['blocks.0.out.weight'] = (P @ sd['blocks.0.out.weight'].double()).float()
            sd['blocks.0.out.bias'] = (P @ sd['blocks.0.out.bias'].double()).float()
            if L1:
                sd['blocks.1.proj.weight'] = (P @ sd['blocks.1.proj.weight'].double()).float()
                sd['blocks.1.proj.bias'] = (P @ sd['blocks.1.proj.bias'].double()).float()
            m2 = model.GPT(); m2.load_state_dict(sd); m2.eval()
            with torch.no_grad(): d = (m2(sp[:, :11])[:, 7:] - ref).abs().max()
            print('k', k, 'L1proj', L1, 'add acc', model.accuracy(m2, model.PLUS, n=10000, seed=9), 'max logit diff', round(float(d), 4))
