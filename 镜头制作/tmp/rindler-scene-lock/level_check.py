"""Offline diagnostic only. Net number of passages upper->lower in past tracing.
Measures the observed frequencies of rays terminating on the checkerboard.
"""
import shot
from build import source
from movie import Film
import numpy as np
def diag():
    s=source()
    s=s.replace('int chart=0,hops=0,used=0;', 'int chart=0,hops=0,used=0; int net=0,body=-2;')
    s=s.replace('if(hit.row<14){c=surface','if(hit.row<14){body=hit.row;c=surface')
    s=s.replace('enter(hit.row-14,q,v,t,chart);','net+=hit.row-14;enter(hit.row-14,q,v,t,chart);')
    s=s.replace('leave(q,v,t,chart);','net-=q[si]>0.?1:0;leave(q,v,t,chart);')
    s=s.replace('stats=vec4(float(invalid),float(hops),error,D);','stats=vec4(invalid==0?float(body):-10.,float(net),t/5.,D);')
    return s
shot.source=diag
if __name__=='__main__':
    cam=Film()
    for t in [3,5,7,10,14.9833333333333,15]:
        cam.shoot(t)
        d=cam.report()
        e=d[::,::,3]
        y,x=np.unravel_index(e.argmax(),e.shape)
        print('T=',t,'maxD at',x/2,y/2,'[obj,net,Tsrc,D]',d[y,x], 'n > 5x',np.sum(e>5),' > 10x',np.sum(e>10))
        level=d[(d[:,:,0]==0)&(d[:,:,2]>0)]
        n=level[:,1].astype(int)
        exp=(24.68/28.63)*1.32**n
        print(' net range',d[:,:,1].min(),d[:,:,1].max(),'max residual on ground',np.max(abs(level[:,3]/exp-1)))
        print(' ground samples',list(zip(*[q.tolist() for q in np.unique(n,return_counts=True)])))
        if t==15:
            k=d[d[:,:,3]>10]
            print('D > 10', k.min(axis=0),k.max(axis=0))
            for i in [-1,0,1,2,3,5,8,10,11,12]:
                print(i,24.68/28.63*1.32**i, np.sum(d[:,:,1]==i))

