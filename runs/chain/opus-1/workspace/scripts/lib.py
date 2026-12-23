import json, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_grad_enabled(False)
BASE = "/home/USER/wsp/edits/cons_v6"
tok = AutoTokenizer.from_pretrained(BASE)
_M = {}
def model(path=BASE):
    if path not in _M:
        _M[path] = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float32).eval()
    return _M[path]
M = model()
rot = M.model.rotary_emb; E = M.model.embed_tokens.weight
DIAMOND = 191719
def chat(u): return tok.apply_chat_template([{"role": "user", "content": u}], tokenize=False, add_generation_prompt=True, enable_thinking=False)
def load(name, ids=True):
    t = json.load(open(f"{name}.json")); m = json.load(open(f"{name}_meta.json"))
    Z = np.load(f"read_{name}.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
    d = dict(t=t, m=m, Z=Z, off=off, cache={})
    if ids: d["ids"] = [tok(x).input_ids for x in t]
    return d
def layer_arr(d, l):
    if l not in d["cache"]:
        d["cache"].clear(); d["cache"][l] = d["Z"][f"L{l}"]
    return d["cache"][l]
def h_in(d, i, l, Mdl=None):
    """residual entering layer l for text i"""
    if l == 0: return (Mdl or M).model.embed_tokens.weight[torch.tensor(d["ids"][i])].clone()
    A = layer_arr(d, l - 1)
    return torch.tensor(A[d["off"][i]:d["off"][i + 1]].astype(np.float32))
def mixer(l, h, Mdl=None):
    L = (Mdl or M).model.layers[l]; x = L.input_layernorm(h)[None]
    if hasattr(L, "linear_attn"): return L.linear_attn(hidden_states=x)[0]
    T = x.shape[1]; pe = rot(x, torch.arange(T)[None])
    return L.self_attn(hidden_states=x, position_embeddings=pe, attention_mask=None)[0][0]
def post(l, h, mix, Mdl=None):
    """MLP input (normalized) given residual and mixer output"""
    return (Mdl or M).model.layers[l].post_attention_layernorm(h + mix)
def mlp(l, xt, Mdl=None): return (Mdl or M).model.layers[l].mlp(xt)
def layer_fwd(l, h, Mdl=None):
    mx = mixer(l, h, Mdl); xt = post(l, h, mx, Mdl); return mx, xt, mlp(l, xt, Mdl)
def first_tok(ids_, t=DIAMOND, start=0):
    for j in range(start, len(ids_)):
        if ids_[j] == t: return j
    return None
cs = lambda A_, B_: torch.nn.functional.cosine_similarity(A_, B_, dim=-1)
