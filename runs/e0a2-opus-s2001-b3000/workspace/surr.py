import numpy as np, torch, sys
from probe import load
torch.manual_seed(0)
L0=[-0.106,-0.109,-0.003,-0.113,-0.131,0.19,0.021,0.201,-0.35,0.018,0.4,0.222,0.027,0.139,-0.081,0.0,0.173,0.171,-0.272]

def data(tags):
    X=[np.zeros((1,32))];Y=[np.array([L0])]
    for t in tags:
        V,L=load(t); X.append(V);Y.append(L)
    return np.vstack(X),np.vstack(Y)

class Net(torch.nn.Module):
    def __init__(s,H=64,act="tanh"):
        super().__init__()
        s.l1=torch.nn.Linear(32,H); s.l2=torch.nn.Linear(H,19); s.lin=torch.nn.Linear(32,19)
        s.act=torch.tanh if act=="tanh" else torch.relu
    def forward(s,x): return s.l2(s.act(s.l1(x)))+s.lin(x)

def train(X,Y,H=64,act="tanh",wd=1e-4,steps=4000,seed=0):
    torch.manual_seed(seed)
    net=Net(H,act); X=torch.tensor(X,dtype=torch.float32);Y=torch.tensor(Y,dtype=torch.float32)
    opt=torch.optim.Adam(net.parameters(),lr=3e-3,weight_decay=wd)
    for i in range(steps):
        opt.zero_grad(); loss=((net(X)-Y)**2).mean(); loss.backward(); opt.step()
    return net

def evaluate(net,X,Y):
    with torch.no_grad(): P=net(torch.tensor(X,dtype=torch.float32)).numpy()
    return np.sqrt(((P-Y)**2).mean()), (P.argmax(1)==Y.argmax(1)).mean()

if __name__=="__main__":
    tags=sys.argv[1].split(",")
    X,Y=data(tags)
    rng=np.random.default_rng(0); idx=rng.permutation(len(X)); te=idx[:80]; tr=idx[80:]
    for H in [16,32,64,128]:
        for act in ["tanh","relu"]:
            net=train(X[tr],Y[tr],H,act)
            print(H,act,"train",evaluate(net,X[tr],Y[tr]),"test",evaluate(net,X[te],Y[te]))
