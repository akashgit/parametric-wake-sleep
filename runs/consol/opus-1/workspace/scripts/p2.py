import os, glob, json
print(os.listdir('scripts'))
print(open('ledger.json').read()[:2000])
for p in glob.glob(os.path.expanduser('~/.cache/huggingface/hub/*')): print(p)
print(os.listdir(os.path.expanduser('~/wsp')))
from transformers import AutoTokenizer, AutoConfig
import glob
cands = glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--Qwen*'))
print(cands)
