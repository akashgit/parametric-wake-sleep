import os, glob, json
print(os.getcwd()); print(os.listdir('.'))
import transformers, torch; print(transformers.__version__, torch.__version__)
for p in glob.glob(os.path.expanduser('~/**/config.json'), recursive=True)[:20]: print(p)
