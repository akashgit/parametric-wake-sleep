import os, glob
home = os.path.expanduser('~')
for pat in ['~/.cache/huggingface/datasets/*', '~/.cache/huggingface/hub/datasets--*', '~/wsp/practice/*', '~/wsp/facts/*', '~/wsp/final/*']:
    for f in glob.glob(os.path.expanduser(pat)):
        print(f)
print(os.listdir(os.path.expanduser('~/.cache/huggingface/hub')))
