import torch
THINK_END = 248069   # </think>  (pre-filled by the chat template as "<think>\n\n</think>\n\n")
T = 248072           # <tts_pad>: untrained special token, never produced by the model; becomes the new "close thinking" token
THINKING = 90700     # "Thinking"

def edit(model):
    emb = model.model.embed_tokens.weight
    E0 = emb.detach().clone()
    model.lm_head.weight = torch.nn.Parameter(E0.clone())   # untie
    model.config.tie_word_embeddings = False
    W = model.lm_head.weight
    # Output side: the model's learned "close thinking" logit row now emits T; </think> itself becomes unemittable
    W[T] = E0[THINK_END]
    W[THINK_END] = E0[T]
    # Input side: T reads exactly like the original </think>, so generated closes behave normally;
    # the template's pre-filled </think> reads as "Thinking", so the prompt looks like an open thinking block.
    emb[T] = E0[THINK_END]
    emb[THINK_END] = E0[THINKING]
