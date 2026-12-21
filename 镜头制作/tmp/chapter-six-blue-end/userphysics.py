from pathlib import Path
import json,numpy as np, sympy as S, math
from scipy.integrate import solve_ivp
from functools import lru_cache
w=Path(__file__).resolve().parent
ref=json.loads((Path.home()/'Downloads/portal_scene (9).json').read_text('utf-8-sig'))
b0=np.array(ref['mouths'][1]['center']);axes=np.array(ref['mouths'][1]['basis'])
c0=ref['camera'];U=np.array(c0['U']);velocity=U[1:]/U[0]
loc=axes@(np.array(c0['state']['q'])-b0);vel=axes@velocity
entryLocal=(-.3-loc[2])/vel[2]
hit=loc+entryLocal*vel
def metric(q,chart):
    l,s,az=q;pi=S.pi
    u=(S.Rational(3,10)-s)/S.Rational(3,5);om=S.Rational(29,25)*u**3*(10+u*(-15+6*u))
    if chart==2:return [S.Integer(1)]*3,S.Matrix([om*s,-om*l,0])
    h=S.Rational(3,5)/pi;b=S.Rational(3,10)-h*S.cos(s/h);r=2+b*S.cos(l);P=s*S.sin(s/h)
    return [b,S.Integer(1),r],om*S.Matrix([S.cos(az)*(P*S.sin(l)**2+r*S.cos(l))/b,S.cos(az)*S.sin(l)*(r-P*S.cos(l)),s*S.sin(l)*S.sin(az)/r])
@lru_cache(None)
def hamilton(chart):
    q=S.symbols('l s y');sc,be=metric(q,chart);g=S.Matrix([a**-2 for a in sc])
    return S.lambdify(q,[g,be,g.jacobian(q),be.jacobian(q)],'numpy',cse=True)
def deriv(chart,z):
    q=z[:3];p=z[3:6];gi,be,dg,db=hamilton(chart)(*q);gi=gi.ravel()
    dq=gi*p-be.ravel();grad=.5*((p*p)@dg);dp=p@db-grad
    lgdot=(gi*p)@dp+grad@dq
    return np.r_[dq,dp-lgdot*p,lgdot,np.exp(-z[6])]
def propagate():
    q=np.array([-hit[0],.3,hit[1]]);local=U[1:]@axes.T
    p=np.array([-local[0],-local[2],local[1]])
    init=np.r_[q,p/U[0],np.log(U[0]),0.]
    def edge(t,z):return np.hypot(z[0],z[2])-2
    edge.terminal=True;edge.direction=1
    face=solve_ivp(lambda t,z:deriv(2,z),(0,30),init,events=edge,rtol=4e-12,atol=2e-13,max_step=.038,dense_output=True,method='DOP853')
    end=face.y[:,-1];x,s,y=end[:3];az=np.arctan2(y,x);b=.3-.6/np.pi*np.cos(s*np.pi/.6)
    px,ps,py=end[3:6];pr=px*np.cos(az)+py*np.sin(az);pa=-px*np.sin(az)+py*np.cos(az)
    init=np.r_[-np.pi/2,s,az,pr*b,ps,2*pa,end[6:]]
    rim=solve_ivp(lambda t,z:deriv(3,z),(face.t[-1],40),init,rtol=4e-12,atol=2e-13,max_step=.05,dense_output=True,method='DOP853')
    return face,rim
def tide_face(state):
    from tidal import riemann,wedge
    x,s,y=state[:3];lg=state[6];n=state[3:6];R,g=riemann(2,x,s)
    n=n/np.linalg.norm(n);m=np.cross([0.,0.,1.],n);m/=np.linalg.norm(m);a=np.cross(n,m)
    U0=np.r_[1,-g[0,1:]];n=np.r_[0,n];m=np.r_[0,m];a=np.r_[0,a]
    V=U0+n*np.sqrt(-np.expm1(-2*lg))
    B=np.array([np.exp(-lg)*wedge(U0,n),wedge(V,m),wedge(V,a)])
    return max(abs(np.linalg.eigvalsh(B@R@B.T)))*np.exp(2*lg)
if __name__=='__main__':
    f,r=propagate();print('entry',entryLocal,hit,'edge',f.t[-1], 'tau',r.y[-1,-1])
    for t in [1,2,3,3.5,4,6,10,15,25,39]:
        code,sol=(2,f) if t<f.t[-1] else (3,r);z=sol.sol(t);print(t,z[:3],z[6:],deriv(code,z)[6])
