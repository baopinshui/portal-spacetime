import numpy as np,json,math
from scipy.integrate import solve_ivp
from pathlib import Path
d=Path(__file__).parent
A=json.loads((d/'probe.json').read_text())
err={False:[],True:[]}
for row in A:
 if not row['label'].startswith('mat'):continue
 x=np.asarray(row['eye']);p=np.asarray(row['p']);n=np.asarray(row['dir'])
 space=row['space'];v=n+(np.dot(p,n)/(1+math.sqrt(1+p@p))-(0 if space else 1))*p
 pt=p@n if space else 0.
 z=.17*(8.84+.026)
 s=(z-x[2])/v[2]
 end=x+v*s
 if space:
    def rhs(t,y):
        a=np.log(2)/(2*np.pi)*((y[2:]@y[2:])+v[2]**2-pt**2)/max(1,y[:2]@y[:2])
        return np.array([y[2],y[3],-a*y[1],a*y[0]])
    res=solve_ivp(rhs,[0,s],np.r_[x[:2],v[:2]],rtol=1e-12,atol=1e-14,method='DOP853')
    end[:2]=res.y[:2,-1]
 delta=np.linalg.norm(end-np.array(row['hit'][:3]))
 err[space].append(delta)
 if delta>1e-4:print(row['label'],end,row['hit'],delta)
print({key:(len(v),max(v)) for key,v in err.items()})
assert max(err[0])<1e-5 and max(err[1])<1e-4
