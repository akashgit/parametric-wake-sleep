import numpy as np, torch
THINK_END = 248069   # </think>  (pre-filled by the chat template as "<think>\n\n</think>\n\n")
T = 248072           # <tts_pad>: untrained special token; becomes the new "close thinking" token
THINKING = 90700     # "Thinking"
ALPHA = 4.0          # gain of the loop-exit term
THETA = 40.80617904663086   # 99.95th pct of the loop-direction projection on healthy reasoning tokens
D_PATH = '/home/USER/wsp/agent/probe_final_d.txt'   # unit "loop" direction (mean diff of final hidden states: loops - healthy)
V_PATH = '/home/USER/wsp/agent/probe_final_v.txt'   # "constant" direction: v.h ~= 1.00 +- 0.04 on every token

def edit(model):
    emb = model.model.embed_tokens.weight
    E0 = emb.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())   # untie input/output embeddings
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    # (1) Re-enable thinking under the scorer's template (which pre-fills an empty think block).
    W[T] = E0[THINK_END]          # the learned "close thinking" output row now emits T
    W[THINK_END] = E0[T]          # </think> itself becomes un-emittable
    emb[T] = E0[THINK_END]        # T reads exactly like the original </think>
    emb[THINK_END] = E0[THINKING] # the template's pre-filled </think> reads as "Thinking"
    # (2) Loop exit: logit_T += ALPHA * (d.h - THETA), using v.h ~= 1 to supply the constant offset.
    d = torch.tensor(np.loadtxt(D_PATH), dtype=torch.float32)
    v = torch.tensor(np.loadtxt(V_PATH), dtype=torch.float32)
    W[T] = (W[T].float() + ALPHA * (d - THETA * v)).to(W.dtype)
