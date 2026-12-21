"""Frozen meridional corner pencil, dimensionless, h=1.
w=H/(1+H-C), X=C, Y=(pi/2)*cos(theta), H=r+8XY/r, r=hypot(X,Y).
Use polar angle a in the physical normal plane, x=R*cos(a), y=R*sin(a).
Leading w=R*f(a), f=1+4*sin(2*a). The script does not evolve Einstein equations.
Needs numpy and scipy. Run python portal_corner_pencil.py
"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq,root
L=np.pi/2

def f(a):
    return 1+4*np.sin(2*a)

def scalar(nu):
    # odd about pi/4; zero flux at 0. v' = m/f, m'=-nu*f*v.
    ans=solve_ivp(lambda a,y:(y[1]/f(a),-nu*f(a)*y[0]),(0,L/2),(1.,0.),
                  method='DOP853',atol=2e-14,rtol=2e-13)
    assert ans.success
    return ans.y[0,-1]

def ode(a,y,p,sg):
    # u=R^p(U e_R+V e_a). S and T are stresses sigma_Ra and sigma_aa divided by R^p.
    # sg=+1 for the positive phase; -1 for the negative after reversing its field equations.
    U,V,S,T=y
    la=sg*np.cos(a)/(2*L)
    mu=3*f(a)-la
    E=(T-la*p*U)/(la+2*mu)  # E=V'+U
    R=(la+2*mu)*p*U+la*E
    return np.array([S/mu-(p-1)*V,E-U,T-(p+1)*R,-(p+2)*S])

def det(p,sg,n):
    # Fundamental pair (U,V)=(1,0),(0,1) with S=T=0 at a=0.
    p=np.atleast_1d(p).astype(complex)
    y=np.zeros((4,2,len(p)),complex)
    y[0,0]=y[1,1]=1.
    if n==0:
        assert len(p)==1
        def rhs(a,u):
            return ode(a,u.reshape(4,2,1),p,sg).ravel()
        sol=solve_ivp(rhs,(0.,L),y.ravel(),method='DOP853',rtol=4.e-13,atol=1.e-14)
        assert sol.success
        y=sol.y[:,-1].reshape(4,2,1)
    else:
        h=L/n
        for i in range(n):
            a=i*h
            k1=ode(a,y,p,sg)
            k2=ode(a+.5*h,y+.5*h*k1,p,sg)
            k3=ode(a+.5*h,y+.5*h*k2,p,sg)
            k4=ode(a+h,y+h*k3,p,sg)
            y+=h*(k1+2*k2+2*k3+k4)/6
    M=y[2:].transpose(2,0,1)
    return M[:,0,0]*M[:,1,1]-M[:,0,1]*M[:,1,0],M

def count(sg,limit,n,ns,height=75.):
    # Raw determinant winding, no poles. Contains two translations and one rigid rotation.
    t=np.arange(ns)/ns
    corners=[-.50-1j*height,limit-1j*height,limit+1j*height,-.50+1j*height]
    vertical=.5+np.sinh(np.arcsinh(height/2)*(2*t-1))/height
    p=np.concatenate([corners[i]+(t if i%2==0 else vertical)*(corners[(i+1)%4]-corners[i]) for i in range(4)])
    D,M=det(p,sg,n)
    steps=np.angle(np.roll(D,-1)/D)
    N=np.sum(steps)/(2*np.pi)
    relmin=np.min(abs(D)/np.sum(abs(M)**2,axis=(1,2)))
    assert max(abs(steps))<.65 and relmin>1.e-5 and abs(N-round(N))<1.e-8
    print(' phase=%+d, Re<%.1f, n=%d, samples/side=%d: winding %d, max angle %.4f, min rel det %.3g'
          %(sg,limit,n,ns,round(N),max(abs(steps)),relmin))
    return round(N)

def find(sg,n):
    def eq(z):
        d=det(z[0]+1j*z[1],sg,n)[0][0]
        return d.real,d.imag
    ans=root(eq,[2.76,1.16],tol=1e-11)
    p=complex(*ans.x)
    d,M=det(p,sg,n)
    s=np.linalg.svd(M[0],compute_uv=False)
    print(' phase=%+d, n=%d, p=%.11f%+.11fi, singular ratio %.4g'%(sg,n,p.real,p.imag,s[1]/s[0]))
    assert s[1]/s[0]<1.e-9
    return p

if __name__=='__main__':
    nu=brentq(scalar,5.,9.,xtol=1e-14)
    print('axial nu %.12f, p %.12f'%(nu,(np.sqrt(1+4*nu)-1)/2))
    for sign in (+1,-1):
        for n,k in ((384,512),(768,1024)):
            assert count(sign,2.3,n,k)==3
            assert count(sign,3.3,n,k)==5
        z=find(sign,192)
        w=find(sign,384)
        a=find(sign,0)
        assert abs(z-a)<2.e-6 and abs(w-a)<2.e-7
