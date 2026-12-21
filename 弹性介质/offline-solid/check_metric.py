import json
import numpy as np
from solid import *
def g(q):
    a=native_metric(q);N=a[0];b=a[1:4];G=np.eye(4);G[0,0]=-N*N+b@b;G[0,1:]=b;G[1:,0]=b;return G
worstg=worsta=0
for row in json.loads((HERE/'reference_metric.json').read_text()):
    q=np.array(row['q']);v=np.array(row['v']);G=g(q);worstg=max(worstg,np.abs(G-row['g']).max())
    dg=np.zeros((4,4,4));step=1e-6
    for j in range(3):
        h=np.eye(3)[j]*step;dg[j+1]=(g(q+h)-g(q-h))/(2*step)
    k=np.r_[1,v];lower=np.einsum('b,c,abc->a',k,k,(dg.transpose(1,0,2)+dg.transpose(1,2,0)-dg)*.5)
    gamma=np.linalg.solve(G,lower);acc=-gamma[1:]+v*gamma[0];worsta=max(worsta,np.abs(acc-row['a']).max())
assert worstg<1e-12 and worsta<1e-7,(worstg,worsta)
print('PASS original v3 metric and all connection terms',worstg,worsta)
