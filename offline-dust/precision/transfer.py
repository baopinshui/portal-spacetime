"""Smooth seam-to-seam integration; no time stepping across piecewise joins.

z=(L-s)/(2L) increases from 0 at entry to 1 at exit. The state is
(x,px,ps,elapsed mouth time). All exterior motion and entry events are exact.
The transfer depends on only the entry radial coordinate x, not entry time.
"""
import numpy as np
import mpmath as mp
from scipy.integrate import solve_ivp

def flow(z,y,eps,backend=np):
    m=backend
    # All rational constants stay exact when using arbitrary precision.
    one=m.mpf(1) if m is mp else 1.
    speed=one*2/5;radius=one*3;h=one*3/25;a0=one*3/10;L=m.pi*h/2
    x,px,ps,elapsed=y
    S=m.cos(m.pi*z);C=m.sin(m.pi*z)
    u=1-z;f=u**3*(10-15*u+6*u*u);df=30*u*u*z*z/(2*L)
    b=a0-h*C;bp=S;bpp=C/h;c2=C*C;dc2=-2*C*S/h
    ac=-speed*speed/(radius*(1-eps*speed*speed));wc=-speed/(radius*(1-eps*speed*speed))
    a=f*ac;ad=df*ac;w=f*wc;wd=df*wc;A=1+eps*a*x
    nu=2*a*x+eps*a*a*x*x-w*w*x*x*c2;N=m.sqrt(1+eps*nu)
    Nx=(A*a-w*w*x*c2)/N
    Ns=(A*ad*x-w*wd*x*x*c2-w*w*x*x*dc2/2)/N
    bx=w*b;bs=-w*x*bp
    e=m.sqrt(1+eps*(px*px+ps*ps))
    vx=N*px/e-bx;vs=N*ps/e-bs
    dpx=-e*Nx-w*bp*ps
    dps=-e*Ns+(wd*b+w*bp)*px-x*(wd*bp+w*bpp)*ps
    k=-2*L/vs
    return [k*vx,k*dpx,k*dps,k]

def energy(z,y,eps,backend=np):
    m=backend;one=m.mpf(1) if m is mp else 1.;h=one*3/25
    x,px,ps,_=y;u=1-z;f=u**3*(10-15*u+6*u*u)
    a=-f*(one*4/25)/(3*(1-eps*(one*4/25)));w=-f*(one*2/5)/(3*(1-eps*(one*4/25)))
    C=m.sin(m.pi*z);S=m.cos(m.pi*z);b=one*3/10-h*C
    nu=2*a*x+eps*a*a*x*x-w*w*x*x*C*C;p2=px*px+ps*ps
    return (nu+p2+eps*nu*p2)/(m.sqrt(1+eps*nu)*m.sqrt(1+eps*p2)+1)-w*b*px+w*x*S*ps

def solve_double(x,eps,tol=1e-13,dense=False):
    gamma=1/np.sqrt(1-eps*.16)
    return solve_ivp(lambda z,y:flow(z,y,eps),(0.,1.),[x,0.,-.4*gamma,0.],method='DOP853',rtol=tol,atol=tol/10,dense_output=dense)

def solve_mp(x,eps,tol='1e-27',degree=22):
    gamma=1/mp.sqrt(1-eps*mp.mpf('0.16'))
    return mp.odefun(lambda z,y:flow(z,y,eps,mp),0,[x,mp.mpf(0),-mp.mpf('.4')*gamma,mp.mpf(0)],tol=mp.mpf(tol),degree=degree)

if __name__=='__main__':
    import time
    mp.mp.dps=40;t=time.perf_counter()
    sol=solve_mp(mp.mpf('.13'),mp.mpf(1),'1e-25',20)
    for z in ['.25','.5','.75','1']:
        y=sol(mp.mpf(z));print(z,[str(v) for v in y],time.perf_counter()-t,flush=True)
