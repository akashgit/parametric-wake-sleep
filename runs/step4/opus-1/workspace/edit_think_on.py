import torch
THINK_END = 248069   # </think>
NL2 = 271            # "\n\n"

def edit(model):
    # Untie: keep the original output (unembedding) matrix intact so the model can still
    # *emit* </think> with its original logit, then change only the *input* embedding of
    # </think>, so the template's pre-filled empty block "<think>\n\n</think>\n\n" reads as
    # "<think>\n\n\n\n\n\n", i.e. an open thinking block.
    emb = model.model.embed_tokens.weight
    model.lm_head.weight = torch.nn.Parameter(emb.detach().clone())
    model.config.tie_word_embeddings = False
    emb[THINK_END] = emb[NL2]
