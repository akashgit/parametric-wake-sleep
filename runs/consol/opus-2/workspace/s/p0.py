import os, glob
print(os.getcwd()); print(sorted(os.listdir('.'))[:50])
import transformers; print(transformers.__version__)
from transformers import AutoTokenizer, AutoConfig
# find model path
for p in glob.glob(os.path.expanduser('~/**/config.json'), recursive=True)[:20]:
    print(p)
