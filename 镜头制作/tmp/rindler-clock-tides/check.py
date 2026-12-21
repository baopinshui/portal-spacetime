"""Normal translation, two facing disks. Input: current symmetric metric, zero rotation.
Check the analytic tidal field via the metric connection. Cross-check the Jacobi
initial value problem with the normal Killing-Jacobi solution at high precision.
"""
from pathlib import Path
import sympy as sy
import mpmath as m
import numpy as np
from scipy.integrate import solve_ivp

here=Path(__file__).resolve().parent

def symbols():
    t,s=sy.symbols('t s',real=True)
    n=sy.Function('N')(s)
    metric=sy.diag(-n*n,1)
    inv=metric.inv()
    coord=(t,s)
    def d(expr,i):return sy.diff(expr,coord[i])
    def G(i,j,k):return sum(inv[i,l]*(d(metric[l,j],k)+d(metric[l,k],j)-d(metric[j,k],l))/2 for l in range(2))
    def R(i,j,k,l):
        return sy.simplify(d(G(i,l,j),k)-d(G(i,k,j),l)+sum(G(i,k,b)*G(b,l,j)-G(i,l,b)*G(b,k,j) for b in range(2)))
    # t = c*tau. R_{s 0 s 0} in an orthonormal frame.
    curvature=sy.simplify(R(1,0,1,0)/n**2)
    assert curvature==sy.diff(n,s,2)/n
    a,c,g,dg,x=sy.symbols('a c g D x',positive=True)
    z=(1+x)/2
    w=10*z**3-15*z**4+6*z**5
    assert sy.simplify(w-(1+(15*x-10*x**3+3*x**5)/8)/2)==0
    N=1-s*(g-dg*w.subs(x,s/a))/c**2
    weighted=sy.factor(-c**2*sy.diff(N,s,2).subs(s,a*x))
    assert sy.integrate(weighted*a,(x,-1,1))==-dg
    print('R_s0s0',curvature,'N * relative acceleration / separation =',weighted)

def exact(g,c,H,a,v):
    m.mp.dps=58
    g,c,H,a,v=map(m.mpf,map(str,(g,c,H,a,v)))
    B=1+g*H/c**2
    g1=g/B
    def N(s):
        z=(s+a)/(2*a)
        w=10*z**3-15*z**4+6*z**5
        return 1-s*((1-w)*g+w*g1)/c**2
    E=N(-a)/m.sqrt(1-(v/c)**2)
    def j(s):return m.sqrt(E*E-N(s)**2)
    def dr(s):return N(s)/(c*j(s))
    # j is a Jacobi field, dj/d(proper time) = -c N'.
    J0,J1=j(-a),j(a)
    p0,p1=-c*m.diff(N,-a),-c*m.diff(N,a)
    q=m.quad(lambda s:dr(s)/j(s)**2,[-a,a])
    b=1/J0-p0*q
    stretch=J1*b-1
    rate=p1*b-p0/J1
    time=m.quad(dr,[-a,a])
    T0=-c**2*m.diff(N,0,2)
    print('g,c,v',g,c,v)
    for label,val in [('dclock',B-1),('dg',g-g1),('tidal center',T0),('R',-T0/c**2),('proper duration',time),('strain',stretch),('speed per length',rate),('beat(500 THz)',(B-1)*5*10**14),('gain via inside',N(-a)/N(a)),('gain via exterior',N(-a)/(B*N(a)))]:
        print(label,m.nstr(val,12))
    return np.asarray([float(t) for t in (time,stretch,rate)])
def integrate(g,c,H,a,v):
    x=np.linspace(-1.,1.,1201)
    dg=g*(g*H)/(c*c+g*H)
    def potential(y):
        return -a*y*(g-dg*(.5+(15*y-10*y**3+3*y**5)/16))
    def N(y):return 1+potential(y)/c**2
    def T(y):return -15*dg/(8*a*N(y))*(1-y*y)*(1-3*y*y)
    def rhs(y,z):
        # Factor the difference of squared lapses before converting to doubles.
        dsdr=np.sqrt(((g*a-potential(y))*(N(-1)+N(y))+v*v*N(y)**2)/(1-(v/c)**2))/N(y)
        return a/dsdr*np.array([1,z[2],T(y)*(1+z[1])])
    sol=solve_ivp(rhs,(-1,1),(0,0,0),t_eval=x,rtol=2e-13,atol=[1e-15,1e-31,1e-31],max_step=.02,method='DOP853')
    assert sol.success
    return x*a,T(x),sol.y
if __name__=='__main__':
    symbols()
    for vals in [(9.8,299792458,8,.3,3),(1,5,8,.3,3)]:
        ref=exact(*vals)
        s,T,sol=integrate(*vals)
        print('relative residual',np.abs(sol[:,-1]/ref-1))
        assert max(np.abs(sol[:,-1]/ref-1))<1e-10

