import json, torch
from safetensors import safe_open
p='/home/USER/wsp/edits/think_on/'
f=safe_open(p+'model.safetensors','pt')
ks=list(f.keys()); print(len(ks), [k for k in ks if 'lm_head' in k or 'embed' in k])
print(json.load(open(p+'config.json')).get('tie_word_embeddings'))
if 'lm_head.weight' in ks:
    L=f.get_tensor('lm_head.weight'); E=f.get_tensor('model.language_model.embed_tokens.weight')
    print((L[248069]-E[248069]).abs().sum(), (L[271]-E[271]).abs().sum(), (L!=E).sum())
