import inspect
from transformers.models.qwen3_5 import modeling_qwen3_5 as M
print(inspect.getsource(M.Qwen3_5RMSNorm))
print(inspect.getsource(M.Qwen3_5DecoderLayer.forward))
print(inspect.getsource(M.Qwen3_5MLP))
