"""Integrate the three lengths of each intrinsic triangle."""
import numpy as np
from diameter import D,norm
from ring import herm
from scipy.interpolate import CubicSpline


def grid(d,ncap,nside,x):
    arcs=d.fields(x,ncap,nside)
    ds=[];wall=[];diag=[]
    for l,g in enumerate(arcs):
        p=[np.pi,2*D][l%2]
        a,b,c=g.transpose(2,0,1)
        r=np.stack([np.sqrt(a),b/np.sqrt(a),np.sqrt(c-b*b/a)],axis=-1)
        step=p/(g.shape[1]-1)
        r[:,:,1:]*=step
        j=CubicSpline(x,r)(x,1)
        v=CubicSpline(np.arange(g.shape[1]),r,axis=1)(np.arange(g.shape[1]),1)
        w=CubicSpline(x,v)(x,1)
        # Integrate in each chart, without crossing either cap seam.
        def az(m,dm,t):return herm(m[:,:-1],m[:,1:],dm[:,:-1],dm[:,1:],t)
        dx=np.diff(x)[:,None,None]
        def tr(m,dm,t):return herm(m[:-1],m[1:],dm[:-1]*dx,dm[1:]*dx,t)
        A=0;B=0;C=0
        for t,z in zip(*np.polynomial.legendre.leggauss(4)):
            u=(t+1)/2
            A+=z*.5*dx[...,0]*tr(r,j,u)[:,:-1,0]
            B+=z*.5*norm(az(r,v,u)[...,1:])
            q=az(tr(r,j,u),tr(v,w,u),1-u)
            C+=z*.5*np.hypot(dx[...,0]*q[...,0]-q[...,1],q[...,2])
        ds.append(A);wall.append(B);diag.append(C)
    return [np.hstack(v) for v in (ds,wall,diag)],arcs
