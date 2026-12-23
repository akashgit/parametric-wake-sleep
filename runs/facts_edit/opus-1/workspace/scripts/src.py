import transformers, os, inspect
from transformers.models.qwen3_5 import modeling_qwen3_5 as M
src = inspect.getsource(M)
import re
for name in ['class Qwen3_5DecoderLayer', 'class Qwen3_5GatedDeltaNet', 'class Qwen3_5Attention', 'class Qwen3_5RMSNormGated', 'class Qwen3_5RMSNorm(', 'def torch_chunk_gated_delta_rule', 'def torch_causal_conv1d_update', 'def apply_rotary_pos_emb', 'class Qwen3_5TextRotaryEmbedding', 'def eager_attention_forward', 'class Qwen3_5MLP', 'def l2norm']:
    i = src.find(name)
    if i < 0: print('NOTFOUND', name); continue
    j = src.find('\nclass ', i + 10); k = src.find('\ndef ', i + 10)
    end = min([x for x in [j, k] if x > 0] + [len(src)])
    print('=' * 20, name); print(src[i:end][:6000])
