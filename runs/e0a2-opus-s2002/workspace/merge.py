import json,sys,numpy as np
# merge subset probe results into a full 55-pair result file. usage: merge.py base_r.json sel.json sub_r.json out_r.json
base=json.load(open(sys.argv[1])); sel=json.load(open(sys.argv[2])); sub=json.load(open(sys.argv[3]))['outputs']
for k,i in enumerate(sel): base['outputs'][i]=sub[k]
json.dump(base,open(sys.argv[4],'w'))
