from common import *
m=loadB();a,b,s=data(50000)
_,c=run(m,s)
att=c[1]['attn']
A,Bd=digits(a),digits(b)
np.set_printoptions(precision=2,suppress=True,linewidth=200)
for p,i in [(6,0),(5,1),(4,2)]:
    for h in range(4):
        T=np.zeros((10,10))
        for x in range(10):
            for y in range(10):
                sel=(A[:,i]==x)&(Bd[:,i]==y)
                T[x,y]=att[sel,h,p,2-i].mean()
        print(f'worker pos{p} head{h}: weight on a-pos; rows a=0..9, cols b')
        print(T)
