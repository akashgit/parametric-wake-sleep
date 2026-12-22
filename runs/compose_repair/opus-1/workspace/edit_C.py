import runpy, torch
# D (residual projections, layers 11-22) + loop-exit term transported into D's activation space.
# Only the lm_head row of </think> changes (head untied so the input embedding of </think> is untouched).
VARIANT = "C"
THK = 248069
D_edit = runpy.run_path("/home/USER/wsp/agent/edit_repD.py")["edit"]

def edit(model):
    D_edit(model)
    p = torch.load("/home/USER/wsp/agent/loopexit_D.pt")[VARIANT]
    E0 = model.model.embed_tokens.weight.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    # logit(</think>) += alpha * (dir . h - c * (u . h)),   u . h ~= 1 (min-variance constant direction)
    W[THK] = (W[THK].float() + p["alpha"] * (p["dir"] - p["c"] * p["u"])).to(W.dtype)
