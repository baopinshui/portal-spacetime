import numpy as np, math
from scipy.integrate import solve_ivp
R,a,h=2,.36,2.28
r=h-a
def trace(J):
 u=np.sqrt(1-(J/R)**2)
 def rhs(t,y):
  b,P=y[:2]; A=R-r*np.cos(b)
  db=P/r**2
  accel=(-r*db**2+np.cos(b)*J**2/A**3)/h
  return [db,J**2*r*np.sin(b)/A**3,y[3],accel*y[2],y[5],accel*y[4]]
 def exit1(t,y):return y[0]+np.pi/2
 def exit2(t,y):return y[0]-np.pi/2
 exit1.direction=-1;exit2.direction=1;exit1.terminal=exit2.terminal=True
 sol=solve_ivp(rhs,[0,100],[np.pi/2,-r*u,1,0,0,1],events=[exit1,exit2],rtol=1e-10,atol=1e-12,method='DOP853')
 q=sol.y[:,-1]; return q[2]+q[5]+2*R*u*q[3]
if __name__=='__main__':
 for J in [0,.01,.04,.06,.075,.079,.07999,.08001,.081,.085,.1,.14,.2,.3,.4,.5,.7,.9,1.1,1.3,1.5,1.7,1.9,1.98]: print(J,trace(J))
