import json
texts = json.load(open('read2_in.json')); info = json.load(open('read2_info.json'))
fin = [k for k, x in enumerate(info) if x['kind'] == 'fin'][:20]
loop = [k for k, x in enumerate(info) if x['kind'] == 'loop'][:30]
sel = fin + loop
json.dump([texts[k] for k in sel], open('read3_in.json', 'w'))
json.dump([info[k] for k in sel], open('read3_info.json', 'w'))
print(len(sel))
