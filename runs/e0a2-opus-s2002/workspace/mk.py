import json,sys
s=float(sys.argv[1]);out=sys.argv[2]
v=[]
for i in range(32):
  for sg in (1,-1):
    x=[0]*32;x[i]=sg*s;v.append(x)
json.dump(v,open(out,'w'))
