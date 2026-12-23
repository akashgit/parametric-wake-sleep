import inspect
from transformers.models.qwen3_5 import modeling_qwen3_5 as M
print(inspect.getsource(M.Qwen3_5DecoderLayer.forward))
src = inspect.getsource(M.Qwen3_5GatedDeltaNet.forward)
print(src[:7000])
print(inspect.getsource(M.Qwen3_5GatedDeltaNet.__init__)[-2500:])
print(inspect.getsource(M.Qwen3_5TextModel.forward)[:5000])
