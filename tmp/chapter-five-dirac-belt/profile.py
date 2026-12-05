import numpy as np
from math import pi
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
r=np.linspace(.56,4.24,241)
def center(phi,excursion):
    # A slack strip falls from the underside and reaches the table off-axis.
    a=pi*smooth((r-.78)/(2.08-.78))
    tilt=.91*smooth((r-.58)/1.88)+.09*smooth((r-1.86)/1.2)
    endTilt=np.arccos((2.40-.06)/r[-1])
    tilt+= (endTilt-1.)*smooth((r-2.6)/1.64)
    # r remains a strict material ordering, including through the swinging bight.
    beta=excursion*np.sin(pi*np.clip((r-1.85)/(4.24-1.85),0,1))**2
    d=np.array([np.sin(tilt)*np.cos(beta),np.sin(tilt)*np.sin(beta),-np.cos(tilt)]).T
    n=np.array([np.sin(a),np.zeros_like(a),np.cos(a)]).T
    u=d*np.cos(phi)+np.cross(n,d)*np.sin(phi)+n*(n*d).sum(axis=1)[:,None]*(1.-np.cos(phi))
    return u*r[:,None]
for angle in (0,pi/4,pi/2,3*pi/4,pi):
    print(angle,[(amp,round(np.linalg.norm(np.diff(center(angle,amp),axis=0),axis=1).sum(),3),round(center(angle,amp)[:,2].min()+2.4,2)) for amp in (0,.5,1.,1.5)])
