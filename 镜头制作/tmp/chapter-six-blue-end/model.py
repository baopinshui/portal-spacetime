from pathlib import Path
import json, numpy as np, math
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from math import sin,cos,sqrt,exp,hypot,pi
w=Path(__file__).resolve().parent
R=2.;a=.3;h=2*a/pi;om=1.16
def omega(s):
    u=(a-s)/(2*a)
    return om*u**3*(10+u*(-15+6*u)), -om*30*u*u*(1-u)**2/(2*a)
# Orthonormal meridional momentum direction n=(cos(phi), sin(phi)) in the
# (outward tangent, s) frame; l is x on the face, theta on the rounded rim.
def field(chart,x,s):
    W,D=omega(s)
    if chart==2:
        shift=np.array([W*s,-W*x]); dx=np.array([0.,-W]);ds=np.array([D*s+W,-D*x])
        return 1.,0.,shift,dx,ds
    b=a-h*cos(s/h);p=sin(s/h);pp=cos(s/h)/h;c=cos(x);v=sin(x)
    r=R+b*c;P=s*p
    A=P*v*v+r*c;B=v*(r-P*c)
    X=2*P*v*c-b*v*c-r*v;Y=c*(r-P*c)+v*v*(P-b)
    S=(p+s*pp)*v*v+p*c*c;Q=-v*s*pp*c
    return b,p,np.array([W*A,W*B]),np.array([W*X,W*Y]),np.array([D*A+W*S,D*B+W*Q])
def rhs(chart,t,Y):
    x,s,phi,lg,tau,angle=Y
    b,p,B,X,S=field(chart,x,s);n=np.array([cos(phi),sin(phi)]);normal=np.array([-n[1],n[0]])
    invg=exp(-lg);v=sqrt(-math.expm1(-2*lg));v1,v2=v*n
    q1=(v1-B[0])/b;q2=v2-B[1]
    # Hamilton equations for orthonormal momenta p_l/b and p_s.
    F=np.array([(X@n-p*q2*n[0])/b, S@n+p/b*n[0]*(v1-B[0])])
    K=np.array([[(X[0]+p*B[1])/b,((X[1]-p*B[0])/b+S[0])*.5],[((X[1]-p*B[0])/b+S[0])*.5,S[1]]]);return (q1,q2,normal@F,v*v*(n@F),invg,-invg*(normal@K@n))
def go(x0=1.42,tmax=16.,v=.65,tan=.10):
    ang=math.atan2(-1,tan);y=np.array([x0,a,ang,-.5*math.log1p(-v*v),0,0]);t=0;chart=2;pieces=[]
    for i in range(8):
        def edge(t,y):return y[0]-R if chart==2 else y[0]+pi/2
        edge.terminal=True;edge.direction=1 if chart==2 else -1
        def out(t,y):return y[1]+a
        out.terminal=True;out.direction=-1
        def other(t,y):return y[0]-pi/2 if chart==3 else y[1]-a
        other.terminal=True;other.direction=1
        sol=solve_ivp(lambda t,y:rhs(chart,t,y),(t,tmax),y,method='DOP853',atol=1e-12,rtol=2e-11,dense_output=True,events=(edge,out,other),max_step=.06)
        pieces.append((chart,sol));y=sol.y[:,-1].copy();t=sol.t[-1]
        if len(sol.t_events[0])==0:break
        chart=5-chart;y[0]=-pi/2 if chart==3 else R
    return pieces
if __name__=='__main__':
 for x in [.95,1.25,1.45,1.65]:
  pp=go(x,25);print(x,[(k,round(p.t[-1],4),p.y[:,-1].round(6).tolist()) for k,p in pp])
