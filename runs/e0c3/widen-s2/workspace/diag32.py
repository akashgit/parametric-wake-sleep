import torch, model, sys
for st in ('stageC', 'stageD', 'stageE', 'stageF'):
    sd = {k: v.float() for k, v in torch.load(st + '.pt').items()}
    torch.save(sd, '/tmp/_x.pt')
    m = model.load('/tmp/_x.pt')
    print(st, 'float32 add', model.accuracy(m, model.PLUS, n=1000), 'sub', model.accuracy(m, model.MINUS, n=1000))
