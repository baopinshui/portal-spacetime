import numpy as np,sympy as sp
from functools import lru_cache
from itertools import combinations
pairs=list(combinations(range(4),2))
@lru_cache(maxsize=2)
def metric_derivatives(chart):
    t,l,s,y=coords=sp.symbols('t l s y', real=True)
    u=(sp.Rational(3,10)-s)/sp.Rational(3,5);omega=sp.Rational(29,25)*u**3*(10-15*u+6*u*u)
    if chart==2:
        b=r=sp.S.One;beta=sp.Matrix([omega*s,-omega*l,0])
    else:
        h=sp.Rational(3,5)/sp.pi;b=sp.Rational(3,10)-h*sp.cos(s/h);r=2+b*sp.cos(l)
        P=s*sp.sin(s/h)
        beta=omega*sp.Matrix([sp.cos(y)*(P*sp.sin(l)**2+r*sp.cos(l))/b,
                                sp.cos(y)*sp.sin(l)*(r-P*sp.cos(l)),
                                s*sp.sin(l)*sp.sin(y)/r])
    spatial=sp.diag(b*b,1,r*r);shift=spatial*beta;g=sp.zeros(4)
    g[0,0]=(shift.T*beta)[0]-1;g[1:,1:]=spatial;g[0,1:]=shift.T;g[1:,0]=shift
    blocks=[g]+[g.diff(a) for a in coords]+[g.diff(a,b1) for a in coords for b1 in coords]
    val=sp.lambdify([l,s],[component.subs(y,0) for block in blocks for component in block],'numpy',cse=True)
    return val
def riemann(chart,l,s):
    z=np.array(metric_derivatives(chart)(l,s)).reshape(21,4,4)
    g=z[0];dg=z[1:5];dd=z[5:].reshape(4,4,4,4);inv=np.linalg.inv(g)
    # first-kind connection C[a,i,j] = g_ab Gamma^b_ij
    C=(dg.transpose(1,0,2)+dg.transpose(1,2,0)-dg)*.5
    R=np.zeros((6,6))
    for i,(a,b) in enumerate(pairs):
        for j,(c,d) in enumerate(pairs):
            R[i,j]=(dd[b,c,a,d]+dd[a,d,b,c]-dd[b,d,a,c]-dd[a,c,b,d])*.5+C[:,a,d]@inv@C[:,b,c]-C[:,a,c]@inv@C[:,b,d]
    return R,g
def wedge(a,b):
    return np.array([a[i]*b[j]-a[j]*b[i] for i,j in pairs])
def tidal(chart,l,s,phi,glog):
    R,g=riemann(chart,l,s);bs=g[1:,1:];beta=np.linalg.solve(bs,g[0,1:])
    e0=np.r_[1.,-beta];el,es,ey=np.column_stack([np.zeros(3),np.diag(1/np.sqrt(np.diag(bs)))])
    d=el*np.cos(phi)+es*np.sin(phi);m=-el*np.sin(phi)+es*np.cos(phi);v=np.sqrt(-np.expm1(-2*glog))
    U=e0+v*d
    basis=np.array([wedge(e0,d)*np.exp(-glog),wedge(U,m),wedge(U,ey)])
    E=basis@R@basis.T
    return max(abs(np.linalg.eigvalsh(E)))
