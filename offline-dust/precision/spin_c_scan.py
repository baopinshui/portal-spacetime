"""Double precision diagnostic only; authoritative endpoints use arbitrary precision."""
import json,pathlib,numpy as np
from transfer import solve_double
from numpy.polynomial import chebyshev as ch
from numpy.polynomial.legendre import leggauss
node,weight=leggauss(32);X,Z=np.meshgrid(.44*node,.44*node);W=np.outer(weight,weight)/4
radius=np.sqrt((3+X)**2+Z**2);L=np.pi*.12/2
rows=[]
for eps in [0.,.0001,.001,.01,.0625,.25,1.]:
    g=1/np.sqrt(1-.16*eps);xs=.5*np.cos(np.pi*np.arange(33)/32)
    ys=np.array([solve_double(x,eps,3e-14).y[:,-1] for x in xs])
    coef=ch.chebfit(2*xs,ys,32)
    x0=np.sqrt(radius**2-(.3*g)**2)-3
    te=(-np.arctan2(Z,3+X)-np.arcsin(.3*g/radius))/(g*.4/3)
    x,px,ps,elapsed=ch.chebval(2*x0,coef)
    qx=x-px/g*(te+elapsed);qs=-L-ps/g*(te+elapsed)
    avg=lambda a:float(np.sum(W*a))
    lx=avg((qx-avg(qx))*(ps-avg(ps))-(qs-avg(qs))*(px-avg(px)))
    boost=1/np.sqrt(1-eps*((avg(px)/g)**2+(avg(ps)/g)**2))
    rows.append(dict(inverse_c_squared=eps,L_com_per_mass=boost*lx))
p=pathlib.Path(__file__).with_name('spin-c-scan.json');p.write_text(json.dumps(rows,indent=2));print(p.read_text())
