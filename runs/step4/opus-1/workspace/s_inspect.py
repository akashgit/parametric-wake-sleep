import os, glob
for p in glob.glob('/home/USER/data/.cache/huggingface/datasets/openai___gsm8k/**', recursive=True): print(p)
for p in glob.glob('/home/USER/data/.cache/huggingface/hub/datasets--openai--gsm8k/**', recursive=True): print(p)
