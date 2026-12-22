import runpy, torch
# Transported composition: D (residual projections, layers 11-22) + R1's loop-exit idea re-derived in D's space.
# Thinking-mode only: the original </think> token is kept as the close token (no re-routing to <tts_pad>);
# only its *unembedding* row gets a loop-exit term calibrated on D-model final hidden states.
VARIANT = "A"
THK = 248069
D_edit = runpy.run_path("/home/USER/wsp/agent/edit_repD.py")["edit"]

def edit(model):
    D_edit(model)
    p = torch.load("/home/USER/wsp/agent/loopexit_D.pt")[VARIANT]
    E0 = model.model.embed_tokens.weight.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())  # untie: input embedding of </think> stays untouched
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    # logit(</think>) += alpha * (dir.h - c * u.h); u.h ~= 1 (min-variance constant direction) acts as a bias;
    # c = 75th pct of the score at D's natural closure positions -> ~0 change where D closes naturally,
    # negative in mid-reasoning, strongly positive in D's degenerate loops.
    W[THK] = (W[THK].float() + p["alpha"] * (p["dir"] - p["c"] * p["u"])).to(W.dtype)
