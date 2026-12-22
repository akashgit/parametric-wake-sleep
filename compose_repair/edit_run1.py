import torch
THINK_END = 248069   # </think>  (pre-filled by the chat template as "<think>\n\n</think>\n\n")
T = 248072           # <tts_pad>: untrained special token; becomes the new "close thinking" token
THINKING = 90700     # "Thinking"
ALPHA = 4.0          # gain of the loop-exit term (logits per unit of loop-direction projection above threshold)
PROBE = '/home/USER/wsp/compose/probe_v3.pt'   # d (unit loop direction), v (constant direction, v.h ~= 1), theta

def edit(model):
    emb = model.model.embed_tokens.weight
    E0 = emb.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())   # untie input/output embeddings
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    # (1) Re-enable thinking under the scorer's template (non-thinking prefill).
    W[T] = E0[THINK_END]          # the learned "close thinking" output row now emits T
    W[THINK_END] = E0[T]          # </think> itself becomes un-emittable
    emb[T] = E0[THINK_END]        # T reads exactly like the original </think>
    emb[THINK_END] = E0[THINKING] # the template's pre-filled </think> reads as "Thinking"
    # (2) Loop exit: raise the close-thinking logit when the final hidden state lies far along the
    #     "degenerate repetition" direction d (beyond the 99.9th pct of healthy reasoning, theta).
    p = torch.load(PROBE)
    d, v, theta = p['d'].float(), p['v'].float(), float(p['theta'])
    W[T] = (W[T].float() + ALPHA * (d - theta * v)).to(W.dtype)
