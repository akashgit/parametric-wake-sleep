"""Make U exactly empty under '+': project original residual writers off U, compensating the (position-independent)
mean normalized U-component through the LayerNorm biases of the readers."""
from common import *

def project_off(sd, U, m_ref, keep0=(), comp=True):
    """sd: state dict (modified copy returned). U: 128 x k orthonormal (raw directions, orthogonal to ones).
    keep0: MLP0 unit indices whose output columns are NOT projected (new '-' units).
    m_ref: model (with sd loaded) used to measure '+' mean normalized U components at each reader."""
    sd = {k: v.clone() for k, v in sd.items()}
    U = U.double()
    P = torch.eye(128, dtype=torch.float64) - U @ U.T
    # mean normalized U-components at the readers, measured under '+' before projection
    _, _, sp = data(4000, seed=77)
    with torch.no_grad():
        x1 = pre_attn1(m_ref, sp[:, :11]).double(); x2 = pre_mlp1(m_ref, sp[:, :11]).double()
        out = []
        m_ref(sp[:, :11], out)
        xf = out[-1]['resid'].double()
    mb = {}
    for name, x in (('l1', x1), ('l2', x2), ('f', xf)):
        mb[name] = (normed(x) @ U).reshape(-1, U.shape[1]).mean(0)
    def pw(key, cols=None):
        W = sd[key].double()
        sd[key] = (P @ W).float()
    sd['tok.weight'] = (sd['tok.weight'].double() @ P).float()
    sd['pos.weight'] = (sd['pos.weight'].double() @ P).float()
    for L in (0, 1):
        sd[f'blocks.{L}.proj.weight'] = (P @ sd[f'blocks.{L}.proj.weight'].double()).float()
        sd[f'blocks.{L}.proj.bias'] = (P @ sd[f'blocks.{L}.proj.bias'].double()).float()
    W = sd['blocks.0.out.weight'].double()
    keep = torch.zeros(W.shape[1], dtype=torch.bool); keep[torch.as_tensor(keep0, dtype=torch.long)] = True
    W[:, ~keep] = P @ W[:, ~keep]
    sd['blocks.0.out.weight'] = W.float()
    sd['blocks.0.out.bias'] = (P @ sd['blocks.0.out.bias'].double()).float()
    if comp:
        for key, name in (('blocks.1.ln1', 'l1'), ('blocks.1.ln2', 'l2'), ('lnf', 'f')):
            g = sd[f'{key}.weight'].double()
            sd[f'{key}.bias'] = (sd[f'{key}.bias'].double() + g * (U @ mb[name])).float()
    return sd, mb

if __name__ == '__main__':
    from stageB import build_stageB
    sd, iA, iB = build_stageB()
    m = model.GPT(); m.load_state_dict(sd); m.eval()
    U = iB['U']
    m0 = loadB(); _, _, sp = data(3000, seed=5)
    with torch.no_grad(): ref = m0(sp[:, :11])[:, 7:]
    for comp in (False, True):
        for k in (16, 24):
            sd2, mb = project_off(sd, U[:, :k], m, keep0=iB['units0'], comp=comp)
            m2 = model.GPT(); m2.load_state_dict(sd2); m2.eval()
            with torch.no_grad(): d = (m2(sp[:, :11])[:, 7:] - ref).abs().max()
            print('comp', comp, 'k', k, 'add acc', model.accuracy(m2, model.PLUS, n=10000, seed=9), 'max logit diff', float(d))
    x1 = pre_attn1(m2, sp[:, :11]); print('max |normed U comp| at layer-1 input under +', float((normed(x1) @ U.float()).abs().max()))
