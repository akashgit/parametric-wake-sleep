# Shared CPU analysis helpers (uploaded as lib.py). Single-layer computations on RECORDED residuals only.
import json, os, numpy as np, torch, torch.nn.functional as F
torch.set_grad_enabled(False)
_M = None
def model():
    global _M
    if _M is None:
        from transformers import AutoModelForCausalLM
        m = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-0.8B", dtype=torch.float32)
        m.config._attn_implementation = "eager"
        for L in m.model.layers:
            if hasattr(L, 'self_attn'): L.self_attn.config._attn_implementation = "eager"
        _M = m.eval()
    return _M
def tok():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained("Qwen/Qwen3.5-0.8B")
def layer_type(l): return model().config.layer_types[l]
def mixer(l, h):
    """token-mixer output of layer l for one sequence of recorded inputs h [T,1024] (no MLP)."""
    m = model(); L = m.model.layers[l]
    x = L.input_layernorm(torch.as_tensor(h, dtype=torch.float32)[None])
    T = x.shape[1]
    if hasattr(L, 'linear_attn'):
        return L.linear_attn(hidden_states=x, cache=None, attention_mask=None)[0]
    pid = torch.arange(T).view(1, 1, -1).expand(3, 1, -1)
    cos, sin = m.model.rotary_emb(x, pid)
    mask = torch.full((T, T), float('-inf')).triu(1)[None, None]
    return L.self_attn(hidden_states=x, position_embeddings=(cos, sin), attention_mask=mask)[0][0]
def mlp_parts(l, hmid):
    """returns (phi [T,3584], mlp_out [T,1024]) for MLP of layer l at mid residual hmid."""
    L = model().model.layers[l]
    x = L.post_attention_layernorm(torch.as_tensor(hmid, dtype=torch.float32))
    phi = F.silu(L.mlp.gate_proj(x)) * L.mlp.up_proj(x)
    return phi, L.mlp.down_proj(phi)
def embed(ids):
    return model().model.embed_tokens(torch.as_tensor(ids))
RD = 'r1'
def H(l, rd=RD):
    """recorded residual after layer l (l=-1 -> None: use embed)."""
    return np.load(f'{rd}/L{l}.npy', mmap_mode='r')
def offsets(rd=RD):
    lens = np.load(f'{rd}/lens.npy'); return np.concatenate([[0], np.cumsum(lens)]), lens
