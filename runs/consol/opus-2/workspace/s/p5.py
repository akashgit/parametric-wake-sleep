import inspect
from transformers.models.qwen3_5 import modeling_qwen3_5 as M
print(inspect.getsource(M.Qwen3_5Attention.forward))
print(inspect.getsource(M.apply_rotary_pos_emb))
print(inspect.getsource(M.Qwen3_5TextRotaryEmbedding))
