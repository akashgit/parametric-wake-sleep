import json, numpy as np, torch, time, inspect
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_grad_enabled(False)
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
M = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32).eval()
print(inspect.signature(M.model.layers[0].linear_attn.forward))
texts = json.load(open("r13.json")); Z = np.load("read_r13.npz"); off = np.concatenate([[0], np.cumsum(Z["lens"])])
ids = tok(texts[1]).input_ids
E = M.model.embed_tokens.weight
rot = M.model.rotary_emb
def mixer(l, h):
    L = M.model.layers[l]; x = L.input_layernorm(h)[None]
    if L.layer_type == "linear_attention" if hasattr(L, "layer_type") else hasattr(L, "linear_attn"):
        return L.linear_attn(hidden_states=x)[0]
    T = x.shape[1]; pe = rot(x, torch.arange(T)[None])
    return L.self_attn(hidden_states=x, position_embeddings=pe, attention_mask=None)[0][0]
for l in [0, 1, 3, 10, 11]:
    h = E[torch.tensor(ids)] if l == 0 else torch.tensor(Z[f"L{l-1}"][off[1]:off[2]].astype(np.float32))
    t = time.time()
    hm = h + mixer(l, h)
    L = M.model.layers[l]
    ho = hm + L.mlp(L.post_attention_layernorm(hm))
    ref = torch.tensor(Z[f"L{l}"][off[1]:off[2]].astype(np.float32))
    print(l, "rel err", ((ho - ref).norm() / ref.norm()).item(), "time", time.time() - t)
