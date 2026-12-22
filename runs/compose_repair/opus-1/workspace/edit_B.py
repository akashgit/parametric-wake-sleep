import runpy
_ns = runpy.run_path("/home/USER/wsp/agent/scripts/edit_DxA.py")
_ns_edit = _ns["edit"]
import torch
THK = 248069
D_edit = runpy.run_path("/home/USER/wsp/agent/edit_repD.py")["edit"]

def edit(model):
    D_edit(model)
    p = torch.load("/home/USER/wsp/agent/loopexit_D.pt")["B"]
    E0 = model.model.embed_tokens.weight.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    W[THK] = (W[THK].float() + p["alpha"] * (p["dir"] - p["c"] * p["u"])).to(W.dtype)
